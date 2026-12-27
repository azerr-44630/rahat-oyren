from __future__ import annotations

import re
import unicodedata

NORMALIZATION_CONTRACT_VERSION = '1'
_APOSTROPHES = str.maketrans({'’': "'", '‘': "'", 'ʼ': "'", '＇': "'", '´': "'", '`': "'", 'ʻ': "'", 'ʹ': "'", '′': "'"})
_QUOTES = str.maketrans({'“': '"', '”': '"', '„': '"', '‟': '"', '«': '"', '»': '"'})
_DASHES = str.maketrans({'−': '-', '‐': '-', '‑': '-', '‒': '-', '–': '-', '—': '-', '―': '-'})
_MATH = str.maketrans({'×': '*', '✕': '*', '÷': '/'})
_WHITESPACE = re.compile(r'\s+')

def normalized_text(value: str) -> str:
    """Create v1 comparison text without mutating the original.

    Apostrophe insertion/removal is intentionally not performed:
    şagirdin and şagird'in remain distinct.
    """
    if not isinstance(value, str):
        raise TypeError('normalized_text yalnız str qəbul edir')
    result = unicodedata.normalize('NFC', value)
    result = result.translate(_APOSTROPHES).translate(_QUOTES)
    result = result.translate(_DASHES).translate(_MATH)
    return _WHITESPACE.sub(' ', result).strip()
