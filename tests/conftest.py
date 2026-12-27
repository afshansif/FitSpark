import pandas as pd
import pytest

from fitspark import config
from fitspark.enrich import enrich


@pytest.fixture(scope="session")
def raw():
    return pd.read_csv(config.RAW_CSV)


@pytest.fixture(scope="session")
def sessions(raw):
    return enrich(raw)


@pytest.fixture(scope="session")
def spark():
    from fitspark.session import get_spark
    s = get_spark("fitspark-tests", cores=2)
    yield s
    s.stop()
