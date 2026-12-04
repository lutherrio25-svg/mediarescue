"""H.264 facts a repair needs from the payload itself: where the NAL units are, and the
geometry the sequence parameter set declares.

When a Matroska loses its `Tracks` element, the only surviving statement of the recording's
true geometry travels in-band: an SPS NAL unit before every IDR frame. `salvage-mkv` compares
that truth against a candidate reference and refuses the transplant when they disagree, because
a mismatched reference produces a file that opens and plays at the wrong size instead of
failing. This module reads the SPS (ITU-T H.264 §7.3.2.1.1) and stops right after the
geometry — everything past the cropping rectangle is not needed and not parsed.
"""
from __future__ import annotations

# profile_idc values that carry the chroma/bit-depth extension block (ITU-T H.264 Table 7-1)
HIGH_PROFILES = {44, 83, 86, 100, 110, 118, 122, 128, 134, 135, 138, 139, 244}


def iter_nals(d: bytes, length_size: int = 4):
    """Yield (nal_type, rbsp) for length-prefixed NAL units that tile the sample exactly.

    Raises ValueError when the units do not tile the sample or a header is malformed — a
    caller sniffing unknown bytes wants 'not this codec' to be an exception, not silence."""
    o = 0
    while o + length_size <= len(d):
        size = int.from_bytes(d[o:o + length_size], "big")
        o += length_size
        if size == 0 or o + size > len(d) or d[o] & 0x80:
            raise ValueError("NAL units do not tile the sample")
        yield d[o] % 32, d[o + 1:o + size]
        o += size
    if o != len(d):
        raise ValueError("NAL units do not tile the sample")


def find_sps(d: bytes, length_size: int = 4) -> bytes | None:
    """The first sequence parameter set RBSP in the sample, or None when there is none
    (including when the sample is not a length-prefixed H.264 sample at all)."""
    try:
        for nal_type, rbsp in iter_nals(d, length_size):
            if nal_type == 7:
                return rbsp
    except ValueError:
        return None
    return None


class _Bits:
    def __init__(self, b: bytes):
        self.b = b
        self.i = 0

    def u(self, n: int) -> int:
        value = 0
        for _ in range(n):
            if self.i // 8 >= len(self.b):
                raise ValueError("SPS ends mid-field")
            value = (value << 1) | ((self.b[self.i // 8] >> (7 - self.i % 8)) & 1)
            self.i += 1
        return value

    def ue(self) -> int:
        zeros = 0
        while self.u(1) == 0:
            zeros += 1
            if zeros > 31:
                raise ValueError("bad exp-golomb code")
        return (1 << zeros) - 1 + self.u(zeros) if zeros else 0

    def se(self) -> int:
        code = self.ue()
        return (code + 1) // 2 if code % 2 else -(code // 2)


def _de_emulate(b: bytes) -> bytes:
    """Undo the 0x000003 emulation prevention the muxer inserts to protect start codes."""
    out = bytearray()
    zeros = 0
    for byte in b:
        if zeros >= 2 and byte == 3:
            zeros = 0
            continue
        out.append(byte)
        zeros = zeros + 1 if byte == 0 else 0
    return bytes(out)


def parse_sps(rbsp: bytes) -> dict:
    """Width, height, profile and chroma from a sequence parameter set RBSP.

    The RBSP is what follows the one-byte NAL header (see `find_sps`); emulation prevention
    bytes are removed here. Raises ValueError when the data ends mid-field or a code is
    impossible — a truncated SPS is damage, not a zero-sized picture."""
    r = _Bits(_de_emulate(rbsp))
    profile = r.u(8)
    r.u(8)                       # constraint flags + reserved bits
    r.u(8)                       # level_idc
    r.ue()                       # seq_parameter_set_id
    chroma, separate = 1, 0
    if profile in HIGH_PROFILES:
        chroma = r.ue()          # chroma_format_idc
        if chroma == 3:
            separate = r.u(1)    # separate_colour_plane_flag
        r.ue()                   # bit_depth_luma_minus8
        r.ue()                   # bit_depth_chroma_minus8
        r.u(1)                   # qpprime_y_zero_transform_bypass_flag
        if r.u(1):               # seq_scaling_matrix_present_flag
            for index in range(12 if chroma == 3 else 8):
                if r.u(1):       # seq_scaling_list_present_flag
                    next_scale, last = 8, 8
                    for _ in range(16 if index < 6 else 64):
                        if next_scale:
                            next_scale = (last + r.se() + 256) % 256
                        last = last if next_scale == 0 else next_scale
    r.ue()                       # log2_max_frame_num_minus4
    order = r.ue()               # pic_order_cnt_type
    if order == 0:
        r.ue()                   # log2_max_pic_order_cnt_lsb_minus4
    elif order == 1:
        r.u(1)                   # delta_pic_order_always_zero_flag
        r.se()                   # offset_for_non_ref_pic
        r.se()                   # offset_for_top_to_bottom_field
        for _ in range(r.ue()):  # num_ref_frames_in_pic_order_cnt_cycle
            r.se()
    r.ue()                       # max_num_ref_frames
    r.u(1)                       # gaps_in_frame_num_value_allowed_flag
    width = (r.ue() + 1) * 16    # pic_width_in_mbs_minus1
    height = (r.ue() + 1) * 16   # pic_height_in_map_units_minus1
    frame_mbs_only = r.u(1)
    if not frame_mbs_only:
        r.u(1)                   # mb_adaptive_frame_field_flag
        height *= 2
    r.u(1)                       # direct_8x8_inference_flag
    if r.u(1):                   # frame_cropping_flag
        left, right, top, bottom = r.ue(), r.ue(), r.ue(), r.ue()
        if chroma == 0 or separate:
            unit_x, unit_y = 1, 2 - frame_mbs_only
        else:
            sub_w, sub_h = {1: (2, 2), 2: (2, 1)}.get(chroma, (1, 1))
            unit_x, unit_y = sub_w, sub_h * (2 - frame_mbs_only)
        width -= (left + right) * unit_x
        height -= (top + bottom) * unit_y
    return {"profile": profile, "chroma": chroma, "width": width, "height": height}
