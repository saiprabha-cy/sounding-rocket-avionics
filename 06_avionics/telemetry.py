"""24-byte telemetry packet with CRC-16/CCITT, a lossy downlink model and a ground-station decoder."""
import random, struct

SYNC = 0xA55A
_FMT = "<HHIBihhIBH"          # sync, seq, t_ms, state, alt_cm, vel_cms, accel_mg, baro_pa, flags, crc
_BODY = "<HHIBihhIB"
PACKET_LEN = struct.calcsize(_FMT)

def crc16_ccitt(data, crc=0xFFFF):
    for b in data:
        crc ^= b << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) & 0xFFFF if crc & 0x8000 else (crc << 1) & 0xFFFF
    return crc

def _clip(v, lo, hi):
    return max(lo, min(hi, int(round(v))))

def encode(seq, t, state, alt_m, vel_ms, accel_ms2, baro_pa, flags=0):
    body = struct.pack(_BODY, SYNC, seq & 0xFFFF, int(t * 1000) & 0xFFFFFFFF, state, _clip(alt_m * 100, -2**31, 2**31 - 1),
                       _clip(vel_ms * 100, -32768, 32767), _clip(accel_ms2 / 9.80665 * 1000, -32768, 32767),
                       _clip(baro_pa, 0, 2**32 - 1), flags & 0xFF)
    return body + struct.pack("<H", crc16_ccitt(body))

def decode(pkt):
    """Returns dict or None if length/sync/CRC is wrong."""
    if len(pkt) != PACKET_LEN: return None
    sync, seq, t_ms, state, alt_cm, vel_cms, acc_mg, baro, flags, crc = struct.unpack(_FMT, pkt)
    if sync != SYNC or crc != crc16_ccitt(pkt[:-2]): return None
    return dict(seq=seq, t=t_ms / 1000.0, state=state, alt_m=alt_cm / 100.0, vel_ms=vel_cms / 100.0,
                accel_g=acc_mg / 1000.0, baro_pa=baro, flags=flags)

class Downlink:
    """Simulated radio: random packet loss and random bit errors (the CRC must catch the latter)."""
    def __init__(self, rng, loss=0.05, ber_pkt=0.01):
        self.rng = rng; self.loss = loss; self.ber = ber_pkt
        self.sent = 0; self.lost = 0; self.corrupted = 0

    def transmit(self, pkt):
        self.sent += 1
        if self.rng.random() < self.loss:
            self.lost += 1; return None
        if self.rng.random() < self.ber:
            b = bytearray(pkt); i = self.rng.randrange(len(b)); b[i] ^= 1 << self.rng.randrange(8); self.corrupted += 1
            return bytes(b)
        return pkt

class GroundStation:
    def __init__(self):
        self.packets = []; self.crc_rejects = 0; self.last_seq = None; self.gaps = 0
    def receive(self, raw):
        if raw is None: return
        d = decode(raw)
        if d is None: self.crc_rejects += 1; return
        if self.last_seq is not None and d["seq"] != (self.last_seq + 1) & 0xFFFF: self.gaps += 1
        self.last_seq = d["seq"]; self.packets.append(d)
