"""
Vector DBC (CAN Database) Parser

Implements a subset of the Vector DBC format — the industry standard for
describing CAN bus message and signal structure. Used at Bosch, Continental,
Delphi, and virtually all automotive OEMs for CAN network documentation.

Supports:
  - BO_ (message) declarations
  - SG_ (signal) declarations with bit position, length, byte order, factor, offset
  - 11-bit (standard) and 29-bit (extended) CAN frame IDs

Reference: Vector Informatik GmbH — DBC File Format Specification
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass
class DBCSignal:
    """A single signal definition within a CAN message."""
    name: str
    start_bit: int
    length: int             # bits
    byte_order: str         # "big_endian" | "little_endian"
    is_signed: bool
    factor: float = 1.0
    offset: float = 0.0
    min_value: float = 0.0
    max_value: float = 0.0
    unit: str = ""
    comment: str = ""

    def decode(self, raw_bytes: bytes) -> float:
        """Decode raw CAN frame bytes to physical signal value."""
        # Extract raw integer from bit position
        raw_int = self._extract_bits(raw_bytes)
        if self.is_signed:
            # Two's complement
            if raw_int >= (1 << (self.length - 1)):
                raw_int -= (1 << self.length)
        return raw_int * self.factor + self.offset

    def _extract_bits(self, data: bytes) -> int:
        """Extract signal bits from CAN data bytes (Intel byte order)."""
        value = 0
        for i in range(self.length):
            bit_pos = self.start_bit + i
            byte_idx = bit_pos // 8
            bit_idx = bit_pos % 8
            if byte_idx < len(data):
                value |= ((data[byte_idx] >> bit_idx) & 1) << i
        return value


@dataclass
class DBCMessage:
    """A CAN message definition."""
    message_id: int         # CAN arbitration ID
    name: str
    dlc: int                # Data Length Code (0-8 bytes)
    transmitter: str = ""
    signals: Dict[str, DBCSignal] = field(default_factory=dict)
    comment: str = ""


class DBCParser:
    """
    Parser for Vector DBC files.

    Usage:
        parser = DBCParser()
        db = parser.parse_file("vehicle_network.dbc")
        message = db.messages[0x7DF]
        value = message.signals["ENGINE_RPM"].decode(can_frame_bytes)
    """

    # Regex patterns for DBC grammar
    _RE_MESSAGE = re.compile(
        r'^BO_\s+(\d+)\s+(\w+)\s*:\s*(\d+)\s+(\w+)',
        re.MULTILINE
    )
    _RE_SIGNAL = re.compile(
        r'^\s+SG_\s+(\w+)\s*:\s*(\d+)\|(\d+)@([01])([+-])\s+'
        r'\(([0-9.eE+\-]+),([0-9.eE+\-]+)\)\s+'
        r'\[([0-9.eE+\-]+)\|([0-9.eE+\-]+)\]\s+"([^"]*)"',
        re.MULTILINE
    )
    _RE_COMMENT_MSG = re.compile(r'CM_\s+BO_\s+(\d+)\s+"([^"]*)"')
    _RE_COMMENT_SIG = re.compile(r'CM_\s+SG_\s+(\d+)\s+(\w+)\s+"([^"]*)"')

    def parse_string(self, content: str) -> "DBCDatabase":
        """Parse DBC content from a string."""
        db = DBCDatabase()

        # Parse messages
        current_msg: Optional[DBCMessage] = None
        for line in content.splitlines():
            # Message definition
            m = self._RE_MESSAGE.match(line)
            if m:
                current_msg = DBCMessage(
                    message_id=int(m.group(1)),
                    name=m.group(2),
                    dlc=int(m.group(3)),
                    transmitter=m.group(4),
                )
                db.messages[current_msg.message_id] = current_msg
                continue

            # Signal definition
            s = self._RE_SIGNAL.match(line)
            if s and current_msg:
                sig = DBCSignal(
                    name=s.group(1),
                    start_bit=int(s.group(2)),
                    length=int(s.group(3)),
                    byte_order="little_endian" if s.group(4) == "1" else "big_endian",
                    is_signed=s.group(5) == "-",
                    factor=float(s.group(6)),
                    offset=float(s.group(7)),
                    min_value=float(s.group(8)),
                    max_value=float(s.group(9)),
                    unit=s.group(10),
                )
                current_msg.signals[sig.name] = sig

        # Parse signal comments
        for m in self._RE_COMMENT_SIG.finditer(content):
            msg_id = int(m.group(1))
            sig_name = m.group(2)
            comment = m.group(3)
            if msg_id in db.messages and sig_name in db.messages[msg_id].signals:
                db.messages[msg_id].signals[sig_name].comment = comment

        return db

    def parse_file(self, path: str) -> "DBCDatabase":
        """Parse a DBC file from disk."""
        with open(path, encoding="utf-8", errors="replace") as f:
            return self.parse_string(f.read())


@dataclass
class DBCDatabase:
    """Parsed DBC database."""
    messages: Dict[int, DBCMessage] = field(default_factory=dict)

    def get_signal(self, message_id: int, signal_name: str) -> Optional[DBCSignal]:
        msg = self.messages.get(message_id)
        if msg:
            return msg.signals.get(signal_name)
        return None

    def decode_frame(self, message_id: int, data: bytes) -> Dict[str, float]:
        """Decode all signals in a CAN frame."""
        msg = self.messages.get(message_id)
        if not msg:
            return {}
        return {name: sig.decode(data) for name, sig in msg.signals.items()}

    def to_summary(self) -> Dict:
        return {
            "message_count": len(self.messages),
            "signal_count": sum(len(m.signals) for m in self.messages.values()),
            "messages": [
                {"id": f"0x{mid:03X}", "name": msg.name, "dlc": msg.dlc,
                 "signals": list(msg.signals.keys())}
                for mid, msg in self.messages.items()
            ],
        }


# ---------------------------------------------------------------------------
# Sample DBC string for demo / testing (subset of a realistic engine DBC)
# ---------------------------------------------------------------------------

SAMPLE_DBC = """
VERSION ""

NS_ :

BS_:

BU_: ECU TCU BCM ADAS

BO_ 780 ENGINE_STATUS : 8 ECU
 SG_ ENGINE_RPM : 0|16@1+ (0.25,0) [0|8000] "rpm" BCM,ADAS
 SG_ COOLANT_TEMP : 16|8@1+ (1,-40) [-40|215] "degC" BCM
 SG_ ENGINE_LOAD : 24|8@1+ (0.39216,0) [0|100] "%" BCM

BO_ 794 THROTTLE_DATA : 4 ECU
 SG_ THROTTLE_POS : 0|8@1+ (0.39216,0) [0|100] "%" BCM,ADAS
 SG_ INTAKE_AIR_TEMP : 8|8@1+ (1,-40) [-40|215] "degC" BCM

BO_ 820 FUEL_DATA : 8 ECU
 SG_ LAMBDA_SENSOR : 0|16@1+ (0.005,0) [0|1.275] "V" BCM
 SG_ SHORT_FUEL_TRIM : 16|8@1- (0.78125,-100) [-100|99.22] "%" BCM

BO_ 834 ELECTRICAL : 4 BCM
 SG_ BATTERY_VOLTAGE : 0|8@1+ (0.0625,6.5) [6.5|22.5] "V" ECU
 SG_ ALT_FIELD_DUTY : 8|8@1+ (0.39216,0) [0|100] "%" ECU

CM_ SG_ 780 ENGINE_RPM "Engine crankshaft speed in RPM";
CM_ SG_ 780 COOLANT_TEMP "Engine coolant temperature";
CM_ SG_ 834 BATTERY_VOLTAGE "12V battery voltage measured at BCM";
"""
