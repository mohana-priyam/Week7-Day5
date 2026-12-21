
import os
import requests
import json
from pathlib import Path

BASE_URL = os.getenv(
    "RAG_URL", "http://localhost:8000"
)

OUTPUT_DIR = Path("outputs")
OUTPUT_DIR.mkdir(exist_ok=True)

login = requests.post(
    f"{BASE_URL}/auth/login",
    json={
        "username": "admin",
        "password": os.getenv(
            "ADMIN_PASSWORD", "ChangeMe123!"
        )
    },
    timeout=30
)

login.raise_for_status()

token = login.json()["access_token"]

headers = {
    "Authorization": f"Bearer {token}"
}

questions = [
    "How many casual leave days are available annually?",
    "What is the work from home policy?",
    "When is monthly salary credited?",
    "How is employee attendance recorded?",
    "When are employee performance reviews conducted?"
]

results = []

for number, question in enumerate(questions, start=1):

    response = requests.post(
        f"{BASE_URL}/ask",
        json={"question": question},
        headers=headers,
        timeout=120
    )

    response.raise_for_status()

    data = response.json()

    result = {
        "test_number": number,
        "question": question,
        "answer": data["answer"],
        "sources": data["sources"],
        "status": "PASS"
    }

    results.append(result)

    print("\n" + "=" * 65)
    print(f"TEST {number}: PASS")
    print("QUESTION:", question)
    print("ANSWER:", data["answer"])
    print("SOURCES:", data["sources"])

output_file = OUTPUT_DIR / "five_question_results.json"

output_file.write_text(
    json.dumps(results, indent=4),
    encoding="utf-8"
)

print("\nAll five RAG questions completed.")
print("Results saved:", output_file)