"""The child session, the mount table and the parity check (rows R002 to R006).

The connector owns the unmodified upstream ``tools/mcp_server.py`` as a
supervised stdio child: it speaks the upstream's newline-delimited JSON-RPC,
mounts the child's declared tool set 1:1 — names, schemas and
``additionalProperties:false`` verbatim — and passes every answer through
unedited. The request path makes no external calls and the connector keeps no
credentials; the clone path and the jurisdiction scope come from the deploy
config at spawn.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import threading
from dataclasses import dataclass, field
from typing import Any

from mcp import types as mt

from .governor import CallGovernor

#: The effect contract every served tool carries (R003). The upstream child is
#: read-only by nature; the connector states the contract itself and never
#: relaxes or invents validation — unknown arguments pass through unmodified
#: and the upstream refuses them.
READ_ONLY_ANNOTATIONS = mt.ToolAnnotations(
    readOnlyHint=True,
    destructiveHint=False,
    idempotentHint=True,
    openWorldHint=True,
)

#: The upstream server the supervised child runs, relative to the clone.
UPSTREAM_SERVER = "tools/mcp_server.py"

#: The pinned declaration of the upstream tool set (R002): the recorded
#: ``tools/list`` answer at the pinned commit, shipped as package data. It is
#: the mount source at build time and the parity baseline the running child is
#: held against at spawn; a pin move reviews and re-records it (R007).
PINNED_DECLARATION = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "pinned", "upstream-tools-list.json"
)


@dataclass(frozen=True)
class ChildConfig:
    """What the deployment hands the child at spawn (R001, R004, R005).

    Every value comes from the deploy config (the rendered compose environment
    of ``pyproject.toml``'s container table); none is invented here.
    """

    clone_path: str = "/var/lib/global-law"
    jurisdictions: tuple[str, ...] = ()
    timeout_s: float = 100.0
    max_queue: int = 64
    min_interval_s: float = 0.0

    @classmethod
    def from_env(cls) -> ChildConfig:
        raw = os.environ.get("GLOBAL_LAW_JURISDICTIONS", "")
        jurisdictions = tuple(
            name.strip() for name in raw.replace(";", ",").split(",") if name.strip()
        )
        return cls(
            clone_path=os.environ.get("GLOBAL_LAW_CLONE_PATH", cls.clone_path),
            jurisdictions=jurisdictions,
            timeout_s=float(os.environ.get("GLOBAL_LAW_TIMEOUT_S", cls.timeout_s)),
            max_queue=int(os.environ.get("GLOBAL_LAW_MAX_QUEUE", cls.max_queue)),
            min_interval_s=float(
                os.environ.get("GLOBAL_LAW_MIN_INTERVAL_S", cls.min_interval_s)
            ),
        )

    def child_environment(self) -> dict[str, str]:
        """The child's environment at spawn: the scope and the clone, nothing else invented."""
        env = {
            "GLOBAL_LAW_CLONE_PATH": self.clone_path,
            "PYTHONUNBUFFERED": "1",
        }
        if self.jurisdictions:
            env["GLOBAL_LAW_JURISDICTIONS"] = ",".join(self.jurisdictions)
        return env


class ChildUnavailable(RuntimeError):
    """The supervised child is not running; the readiness probe decides."""


class ParityDriftError(ChildUnavailable):
    """The running child's tool set differs from the pinned declaration.

    The served surface is the pinned declaration of the upstream tool set; a
    child whose live ``tools/list`` differs has moved without the pin review
    (the parity snapshot fails for review at a pin upgrade). The connector
    fails closed rather than serve a surface the record does not name.
    """

    def __init__(self, drift: list[str]) -> None:
        self.drift = drift
        super().__init__(
            "the child's declared tool set differs from the pinned declaration: "
            + "; ".join(drift)
        )


class ChildSession:
    """One supervised stdio child of the unmodified upstream MCP server.

    The session owns the child process and its newline-delimited JSON-RPC
    conversation: a reader thread routes every reply to the waiting caller.
    The child spawns lazily — at the first call — and a dead child reopens
    before the next call is served. At spawn the session reads the child's
    ``tools/list`` and holds it against the pinned declaration: a drifted
    tool set fails closed (:class:`ParityDriftError`) instead of serving a
    surface the record does not name. Calls serialize through the governor
    (R005); the session itself keeps one conversation at a time by design.
    """

    def __init__(
        self,
        config: ChildConfig,
        *,
        command: list[str] | None = None,
        pinned_tools: list[dict[str, Any]] = (),
    ):
        self.config = config
        self._command = command
        self._pinned_tools = list(pinned_tools)
        self._proc: subprocess.Popen[bytes] | None = None
        self._pending: dict[int, dict[str, Any]] = {}
        self._lock = threading.Lock()
        self._ids = 0
        self._reader: threading.Thread | None = None

    @property
    def running(self) -> bool:
        return self._proc is not None and self._proc.poll() is None

    def ensure_started(self) -> None:
        """The child runs now: spawn it, or reopen it after a death."""
        if not self.running:
            self.start()

    def start(self) -> None:
        """Spawn the child, complete the MCP handshake and hold its tool set
        against the pinned declaration."""
        command = self._command
        if command is None:
            server = os.path.join(self.config.clone_path, UPSTREAM_SERVER)
            if not os.path.isfile(server):
                raise ChildUnavailable(
                    f"the pinned clone holds no {UPSTREAM_SERVER} at "
                    f"{self.config.clone_path}; provision it first "
                    "(deploy/provision.sh)"
                )
            command = [sys.executable, UPSTREAM_SERVER]
        self._proc = subprocess.Popen(
            command,
            cwd=self.config.clone_path,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            env=self.config.child_environment(),
        )
        self._reader = threading.Thread(
            target=self._read_loop, name="global-law-child", daemon=True
        )
        self._reader.start()
        self._request(
            "initialize",
            {
                "protocolVersion": "2025-06-18",
                "capabilities": {},
                "clientInfo": {"name": "global-law-connector", "version": "1"},
            },
            timeout_s=min(self.config.timeout_s, 30.0),
        )
        self._notify("notifications/initialized", {})
        if self._pinned_tools:
            drift = find_parity_drift(self.list_tools(), self._pinned_tools)
            if drift:
                self.close()
                raise ParityDriftError(drift)

    def list_tools(self) -> list[dict[str, Any]]:
        """The child's declared tool set, verbatim (the parity source)."""
        result = self._request("tools/list", {}, timeout_s=self.config.timeout_s)
        tools = result.get("tools") if isinstance(result, dict) else None
        if not isinstance(tools, list):
            raise ChildUnavailable("the child answered tools/list without a tool list")
        return tools

    def call_tool(
        self, name: str, arguments: dict[str, Any], *, timeout_s: float | None = None
    ) -> Any:
        """One ``tools/call`` against the child; the answer passes through unedited.

        The child's whole result — text content, structured content and the
        error flag alike — rides out unchanged (R006); a protocol-level
        refusal from the child rides out as the child stated it (R003: the
        connector never edits or softens a refusal). A dead child reopens
        before the call is served.
        """
        self.ensure_started()
        result = self._request(
            "tools/call",
            {"name": name, "arguments": arguments},
            timeout_s=timeout_s if timeout_s is not None else self.config.timeout_s,
        )
        if isinstance(result, dict) and "error" in result:
            return result["error"]
        return result

    def close(self) -> None:
        proc = self._proc
        if proc is None:
            return
        try:
            if proc.stdin is not None:
                proc.stdin.close()
        except OSError:
            pass
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
        self._proc = None

    # -- the JSON-RPC conversation -----------------------------------------

    def _write(self, message: dict[str, Any]) -> None:
        if self._proc is None or self._proc.stdin is None:
            raise ChildUnavailable("the child session is closed")
        payload = (json.dumps(message, separators=(",", ":")) + "\n").encode()
        self._proc.stdin.write(payload)
        self._proc.stdin.flush()

    def _notify(self, method: str, params: dict[str, Any]) -> None:
        self._write({"jsonrpc": "2.0", "method": method, "params": params})

    def _request(self, method: str, params: dict[str, Any], *, timeout_s: float) -> Any:
        with self._lock:
            if not self.running:
                raise ChildUnavailable("the child session is not running")
            self._ids += 1
            request_id = self._ids
            slot: dict[str, Any] = {"done": threading.Event()}
            self._pending[request_id] = slot
        try:
            self._write(
                {
                    "jsonrpc": "2.0",
                    "id": request_id,
                    "method": method,
                    "params": params,
                }
            )
        except (OSError, ChildUnavailable):
            self._pending.pop(request_id, None)
            raise
        if not slot["done"].wait(timeout_s):
            # The upstream answers a cancellation of the running call (R005):
            # the connector refuses honestly and the child stays supervised.
            self._notify("notifications/cancelled", {"requestId": request_id})
            raise TimeoutError(f"{method} did not answer within {timeout_s:g}s")
        self._pending.pop(request_id, None)
        if "error" in slot:
            return slot
        return slot.get("result")

    def _read_loop(self) -> None:
        proc = self._proc
        if proc is None or proc.stdout is None:
            return
        stream = proc.stdout
        for raw in stream:
            try:
                message = json.loads(raw.decode("utf-8"))
            except (ValueError, UnicodeDecodeError):
                continue
            if not isinstance(message, dict):
                continue
            request_id = message.get("id")
            if not isinstance(request_id, int):
                continue  # a notification or a reply to no request of ours
            with self._lock:
                slot = self._pending.get(request_id)
            if slot is None:
                continue
            routed: dict[str, Any] = {"result": message.get("result")}
            if message.get("error") is not None:
                routed["error"] = message["error"]
            slot.update(routed)
            slot["done"].set()
        with self._lock:
            for slot in self._pending.values():
                slot["done"].set()  # the child died: waiting callers wake empty


@dataclass(frozen=True)
class MountedTool:
    """One upstream tool as the connector serves it: verbatim plus the contract."""

    name: str
    description: str
    input_schema: dict[str, Any]
    annotations: mt.ToolAnnotations = field(
        default_factory=lambda: READ_ONLY_ANNOTATIONS
    )


def build_mount_table(tools: list[dict[str, Any]]) -> list[MountedTool]:
    """The child's declared tool set as the connector mounts it, 1:1 (R002).

    Names, descriptions and input schemas ride verbatim — including
    ``additionalProperties:false`` and every upstream cap. The effect contract
    is the connector's own (R003): read-only, non-destructive, idempotent,
    open-world. Unlisted-but-answered upstream aliases are the upstream's
    policy and pass through per it; the connector invents nothing.
    """
    mounted: list[MountedTool] = []
    for tool in tools:
        name = tool.get("name")
        schema = tool.get("inputSchema")
        if not isinstance(name, str) or not name or not isinstance(schema, dict):
            raise ValueError(
                f"the child declared a tool without a name or schema: {tool!r:.120}"
            )
        mounted.append(
            MountedTool(
                name=name,
                description=str(tool.get("description") or ""),
                input_schema=schema,
            )
        )
    return mounted


def find_parity_drift(
    live: list[dict[str, Any]], recorded: list[dict[str, Any]]
) -> list[str]:
    """Every way a live tool set differs from the recorded snapshot (R002).

    The parity check names each drift — an added tool, a removed tool, a
    changed schema or description — so a pin move that changes the surface
    fails for review instead of passing silently.
    """
    drift: list[str] = []
    live_by_name = {tool.get("name"): tool for tool in live}
    recorded_by_name = {tool.get("name"): tool for tool in recorded}
    for name in sorted(set(live_by_name) - set(recorded_by_name)):
        drift.append(f"added tool: {name}")
    for name in sorted(set(recorded_by_name) - set(live_by_name)):
        drift.append(f"removed tool: {name}")
    for name in sorted(set(live_by_name) & set(recorded_by_name)):
        live_tool, old_tool = live_by_name[name], recorded_by_name[name]
        for key in ("inputSchema", "description"):
            if live_tool.get(key) != old_tool.get(key):
                drift.append(f"changed {key}: {name}")
    return drift


def load_pinned_declaration() -> list[dict[str, Any]]:
    """The pinned upstream tool declaration the connector mounts (R002).

    The recorded ``tools/list`` answer at the pinned commit, shipped as
    package data: the mount source at build time and the parity baseline the
    running child is held against at spawn.
    """
    return load_recorded_snapshot(PINNED_DECLARATION)["result"]["tools"]


def mount_tool_set(server: Any, mounted: list[MountedTool], dispatch: Any) -> None:
    """Mount the mount table on ``server`` through the SDK's tool surface.

    One registered tool per upstream tool: the name, description and input
    schema ride verbatim, the read-only effect contract (R003) rides every
    tool, and ``dispatch`` carries every call to the child unmodified —
    unknown arguments included; the upstream refuses them.
    """
    from fastmcp.tools.function_tool import FunctionTool

    for tool in mounted:

        def call(_name: str = tool.name, **arguments: Any) -> Any:
            return dispatch(_name, arguments)

        server.add_tool(
            FunctionTool(
                fn=call,
                name=tool.name,
                description=tool.description,
                parameters=tool.input_schema,
                annotations=tool.annotations,
            )
        )


def register_mounted_tools(context: Any) -> None:
    """Mount the pinned upstream tool declaration 1:1 (R002, R003).

    The served surface is the pinned declaration of the upstream tool set:
    names, descriptions, schemas and the upstream's caps ride verbatim, the
    read-only effect contract rides every tool. The child is not needed to
    build the surface — it spawns lazily at the first call, held against the
    pinned declaration at spawn: a drifted tool set fails closed
    (:class:`ParityDriftError`) rather than serve a surface the record does
    not name. Every call serializes through the governor (R005); the child's
    answer passes through unedited.
    """
    server = getattr(context, "server", context)
    config = ChildConfig.from_env()
    pinned = load_pinned_declaration()
    session = ChildSession(config, pinned_tools=pinned)
    governor = CallGovernor.from_config(config)

    def dispatch(name: str, arguments: dict[str, Any]) -> Any:
        return governor.run(session, name, arguments)

    mount_tool_set(server, build_mount_table(pinned), dispatch)


def load_recorded_snapshot(path: str | os.PathLike[str]) -> dict[str, Any]:
    """The recorded tools/list snapshot the parity test compares against."""
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)
