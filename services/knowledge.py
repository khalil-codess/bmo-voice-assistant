from dataclasses import dataclass
from typing import Optional


@dataclass
class KnowledgeResult:
    matched: bool
    content: str = ""


LOCAL_FACTS = {
    "insat tunisie": (
        "INSAT Tunisie is the Institut National des Sciences Appliquees et de Technologie, "
        "a public engineering and technology institute in Tunis, Tunisia. It is known for "
        "programs in computer science, networks, industrial computing, instrumentation, "
        "chemistry, biology, and applied sciences."
    ),
    "insat": (
        "If you mean INSAT in Tunisia, it is the Institut National des Sciences Appliquees "
        "et de Technologie, a public engineering and technology institute in Tunis."
    ),
}


def lookup_local_fact(message: str) -> KnowledgeResult:
    normalized = message.lower()
    for key, content in LOCAL_FACTS.items():
        if key in normalized:
            return KnowledgeResult(True, content)
    return KnowledgeResult(False)
