"""
VAPI API wrapper for initiating and managing AI screening calls.
"""
import httpx
from django.conf import settings


class VAPIClient:
    def __init__(self):
        self.base_url = settings.VAPI_BASE_URL
        self.api_key = settings.VAPI_API_KEY

    def _headers(self):
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

    def initiate_call(self, phone_number: str, agent_config: dict) -> dict:
        payload = {
            "phoneNumberId": agent_config.get("phone_number_id", ""),
            "customer": {"number": phone_number},
            "assistant": {
                "name": agent_config.get("agent_name", "Alex"),
                "firstMessage": agent_config.get("greeting", "Hello!"),
                "model": {
                    "provider": "google",
                    "model": "gemini-1.5-flash",
                    "messages": [
                        {
                            "role": "system",
                            "content": self._build_system_prompt(agent_config),
                        }
                    ],
                },
                "voice": {"provider": "11labs", "voiceId": agent_config.get("voice", "rachel")},
                "maxDurationSeconds": agent_config.get("max_duration", 10) * 60,
            },
        }
        with httpx.Client(timeout=30) as client:
            resp = client.post(f"{self.base_url}/call/phone", json=payload, headers=self._headers())
            resp.raise_for_status()
            return resp.json()

    def cancel_call(self, vapi_call_id: str):
        with httpx.Client(timeout=10) as client:
            resp = client.delete(f"{self.base_url}/call/{vapi_call_id}", headers=self._headers())
            return resp.status_code == 204

    def _build_system_prompt(self, agent_config: dict) -> str:
        questions = agent_config.get("questions", [])
        q_text = "\n".join(f"{i+1}. {q}" for i, q in enumerate(questions))
        tone = agent_config.get("tone", "Professional")
        return (
            f"You are {agent_config.get('agent_name', 'Alex')}, an AI HR recruiter. "
            f"Tone: {tone}. Ask the following screening questions one by one:\n{q_text}\n"
            "After all questions, thank the candidate and end the call professionally."
        )


vapi = VAPIClient()
