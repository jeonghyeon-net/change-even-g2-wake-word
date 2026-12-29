"""Read-only comparison of stock Apollo strings and two published message samples."""
from pathlib import Path

from g2lab import evenota

MARKERS = (
    b'ID_MENU_EVEN_AI',
    b'Even AI wake up, showing listening text',
    b'APP_PbNotifyEncodeEvenAICtrl',
    b'APP_PbNotifyEncodeEvenAIEvent',
)
EXPECTED = {
    '2.3.0.24': (0x293cf0, 0x327b54, 0x35ff18, 0x360018),
    '2.5.1.12': (0x2876e4, 0x3307d0, 0x37031c, 0x3703dc),
}


def main():
    for version, expected in EXPECTED.items():
        ota = Path(__file__).with_name('firmware') / (version + '.bin')
        app = evenota.extract(ota.read_bytes(), evenota.REQUIRED_SEGMENT)
        offsets = tuple(app.find(marker) for marker in MARKERS)
        print(version, *(hex(offset) for offset in offsets))
        if offsets != expected:
            raise ValueError(f'{version}: unexpected Apollo string offsets')

    # Fixed one-byte protobuf fields only; not a general BLE or protobuf decoder.
    # Source: COMPANION.md, even-g2-protocol/tests/test_g2_offline.py.
    for label, sample, status in [('WAKE_UP', '080110141a020801', 1),
                                  ('ENTER', '080110421a020802', 2)]:
        data = bytes.fromhex(sample)
        if data[:3] != b'\x08\x01\x10' or data[4:] != bytes((26, 2, 8, status)):
            raise ValueError(f'{label}: unexpected CTRL sample')
        print(f'{label}: command={data[1]} magic={data[3]} status={data[7]}')


if __name__ == '__main__':
    main()
