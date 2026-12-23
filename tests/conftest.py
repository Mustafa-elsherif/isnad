import pytest

from isnad.corpus import Passage
from isnad.engine import Engine

FACTS = [
    ("القاهرة", "القاهرة هي عاصمة جمهورية مصر العربية. تقع المدينة على نهر النيل."),
    ("نهر النيل", "يصب نهر النيل في البحر المتوسط. ويمر النهر بالسودان ومصر."),
    ("الرياض", "الرياض عاصمة المملكة العربية السعودية. وهي أكبر مدنها."),
    ("نجيب محفوظ", "نجيب محفوظ روائي مصري. ولد سنة 1911 في القاهرة. توفي سنة 2006 في الجيزة."),
    ("طه حسين", "طه حسين أديب مصري. ولد سنة 1889 في المنيا. توفي سنة 1973."),
    ("الخوارزمي", "الخوارزمي عالم رياضيات. وضع أسس علم الجبر في بغداد."),
]


@pytest.fixture(scope="session")
def passages():
    return [Passage(f"p{i}", title, text) for i, (title, text) in enumerate(FACTS)]


@pytest.fixture(scope="session")
def engine(passages):
    return Engine(passages)
