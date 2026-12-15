# Her test için 10 sn zaman aşımı (SIGALRM, yalnız Unix).
import signal
import pytest

TEST_ZAMAN_ASIMI = 10


@pytest.fixture(autouse=True)
def _zaman_asimi():
    def _isle(signum, frame):
        raise TimeoutError(f"test {TEST_ZAMAN_ASIMI} sn'yi aştı")

    eski = signal.signal(signal.SIGALRM, _isle)
    signal.alarm(TEST_ZAMAN_ASIMI)
    try:
        yield
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, eski)
