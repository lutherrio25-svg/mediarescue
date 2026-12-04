"""The SPS reader: geometry is the one fact that must not be guessed.

The vectors below are real libx264 output (ffmpeg, `-c:v libx264 -g 15 -pix_fmt yuv420p`,
testsrc2 source), the SPS NAL unit as it travels in-band, emulation prevention bytes included.
160x120 is the interesting one: 120 is not a multiple of 16, so the encoder pads to 128 and
says so through frame cropping — a parser that ignores cropping reports 160x128 and loses the
argument against a wrong reference."""
import pytest

from mediarescue.h264 import find_sps, iter_nals, parse_sps

VECTORS = [
    ("6764000aacd942847e5c0440000003004000000783c4896580", 160, 120),
    ("6764000cacd94141fb0110000003001000000301e0f1429960", 320, 240),
    ("6764000aacd942c4ec0440000003004000000783c4896580", 176, 144),
    ("6764001facd9405005bb0110000003001000000301e0f1831960", 1280, 720),
]


@pytest.mark.parametrize("hex_nal,width,height", VECTORS,
                         ids=[f"{w}x{h}" for _, w, h in VECTORS])
def test_geometry_from_real_encoder_sps(hex_nal, width, height):
    nal = bytes.fromhex(hex_nal)
    assert nal[0] % 32 == 7                     # it really is an SPS NAL
    geo = parse_sps(nal[1:])
    assert (geo["width"], geo["height"]) == (width, height)
    assert geo["profile"] == 100                # libx264 High
    assert geo["chroma"] == 1                   # 4:2:0


def _sample(*nals: bytes, length_size: int = 4) -> bytes:
    return b"".join(len(n).to_bytes(length_size, "big") + n for n in nals)


def test_find_sps_returns_the_rbsp_and_skips_other_units():
    sps_nal = bytes.fromhex(VECTORS[0][0])
    sample = _sample(b"\x06junk", sps_nal, b"\x68pps")
    assert find_sps(sample) == sps_nal[1:]


def test_find_sps_none_on_junk_and_on_a_sample_without_an_sps():
    assert find_sps(b"not nal units at all") is None
    assert find_sps(_sample(b"\x06only sei here")) is None
    assert find_sps(b"\x00\x00\x00\xff") is None     # length says 255 bytes, sample has none


def test_iter_nals_raises_when_units_do_not_tile_the_sample():
    with pytest.raises(ValueError):
        list(iter_nals(_sample(b"\x06ok") + b"\x00"))
    with pytest.raises(ValueError):
        list(iter_nals(b"\x00\x00\x00"))


def test_parse_sps_refuses_a_truncated_sps():
    nal = bytes.fromhex(VECTORS[3][0])
    with pytest.raises(ValueError):
        parse_sps(nal[1:6])       # ends inside the high-profile extension block
    with pytest.raises(ValueError):
        parse_sps(b"")
