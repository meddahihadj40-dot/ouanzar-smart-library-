"""Virtual robot, physical link (/ws/robot) and safety-gated commands."""
from __future__ import annotations
from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect
from pydantic import BaseModel, Field
from ..robot import protocol
from ..robot.physical import SafetyError, physical
from ..robot.sim import simulator
from ..security import audit, limit, require

router = APIRouter()


class Goto(BaseModel):
    section: str = Field(max_length=30)
    accessible: bool = False


class Obstacle(BaseModel):
    x: int
    y: int
    floor: int = 0
    present: bool = True


@router.get("/api/v2/sim/status")
def sim_status():
    return simulator.status()


@router.post("/api/v2/sim/goto", dependencies=[Depends(limit("navigate", 30))])
def sim_goto(body: Goto):
    return simulator.goto(body.section, body.accessible)


@router.post("/api/v2/sim/{action}", dependencies=[Depends(limit("sim", 60))])
def sim_action(action: str):
    fn = {"stop": simulator.stop, "estop": simulator.estop, "estop_reset": simulator.estop_reset}.get(action)
    if action == "reset":
        simulator.reset()
        return simulator.status()
    if not fn:
        raise HTTPException(404, "unknown action")
    return fn()


@router.post("/api/v2/sim-obstacle")
def sim_obstacle(body: Obstacle):
    return simulator.set_obstacle(body.floor, body.x, body.y, body.present)


@router.get("/api/v2/robot/status")
def status(p: dict = Depends(require("librarian"))):
    return physical.status()


class Move(BaseModel):
    left: int = Field(ge=-40, le=40)
    right: int = Field(ge=-40, le=40)
    duration_ms: int = Field(ge=50, le=1000)
    confirm: str


@router.post("/api/v2/robot/arm")
def arm(p: dict = Depends(require("admin"))):
    try:
        physical.arm()
    except SafetyError as e:
        audit(p["sub"], "robot.arm.refused", str(e))
        raise HTTPException(409, str(e))
    audit(p["sub"], "robot.arm")
    return physical.status()


@router.post("/api/v2/robot/move")
async def move(body: Move, p: dict = Depends(require("admin"))):
    if body.confirm != "MOVE":
        raise HTTPException(422, "confirm must be 'MOVE'")
    try:
        seq = await physical.move(body.left, body.right, body.duration_ms)
    except SafetyError as e:
        audit(p["sub"], "robot.move.refused", str(e))
        raise HTTPException(409, str(e))
    audit(p["sub"], "robot.move", f"seq={seq} l={body.left} r={body.right} ms={body.duration_ms}")
    return {"seq": seq, "status": "sent"}


@router.post("/api/v2/robot/estop", dependencies=[Depends(limit("estop", 120))])
async def estop():
    """Anyone near the kiosk may stop the robot: no login on purpose."""
    await physical.stop_async(emergency=True)
    simulator.estop()
    audit("anyone", "robot.estop")
    return {"emergency_stop": True, "note": "Software stop. It does not replace a hardware E-stop button."}


@router.post("/api/v2/robot/estop_reset")
async def estop_reset(p: dict = Depends(require("admin"))):
    await physical.reset_estop()
    audit(p["sub"], "robot.estop_reset")
    return physical.status()


@router.websocket("/ws/robot")
async def robot_socket(ws: WebSocket):
    await ws.accept()
    session = None
    try:
        welcome = physical.handshake(await ws.receive_text(), ws.send_text)
        session = physical.sid
        await ws.send_text(welcome)
        audit("device", "robot.connected", physical.device_id or "")
        if physical.estop_latched:
            await physical.stop_async(emergency=True)
        while physical.sid == session:
            physical.receive(await ws.receive_text())
    except WebSocketDisconnect:
        pass
    except (protocol.ProtocolError, SafetyError) as e:
        audit("device", "robot.rejected", str(e))
        await ws.close(code=4401)
    finally:
        if session and physical.sid == session:      # never drop a newer connection
            physical.disconnect()
            audit("device", "robot.disconnected")
