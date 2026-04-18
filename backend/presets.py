import os
import re


BASE_URL = os.getenv("PUBLIC_BASE_URL", "http://localhost:8000")


PRESET_PERSONAS = [
    {
        "id": "p1",
        "name": "Dr. Chen",
        "face_url": f"{BASE_URL}/public/presets/persona_1.jpg",
        "voice_id": "21m00Tcm4TlvDq8ikWAM",
    },
    {
        "id": "p2",
        "name": "Prof. Martinez",
        "face_url": f"{BASE_URL}/public/presets/persona_2.jpg",
        "voice_id": "AZnzlk1XvdvUeBnXmlld",
    },
    {
        "id": "p3",
        "name": "Dr. Williams",
        "face_url": f"{BASE_URL}/public/presets/persona_3.jpg",
        "voice_id": "29vD33N1CtxCmqQRPOHJ",
    },
]


def clean_script(s: str) -> str:
    s = re.sub(r"\b(um+|uh+|ah+|er+|like)\b", "", s, flags=re.I)
    s = re.sub(r"\s+", " ", s).strip()
    return s[:4500]


def get_persona(persona_id: str) -> dict:
    for persona in PRESET_PERSONAS:
        if persona["id"] == persona_id:
            return persona
    raise ValueError("Selected presenter preset was not found.")
