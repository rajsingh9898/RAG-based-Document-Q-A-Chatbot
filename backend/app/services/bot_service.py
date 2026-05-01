import httpx
from typing import Optional, Dict

class SlackBotService:
    def __init__(self, bot_token: str):
        self.bot_token = bot_token
        self.api_base = "https://slack.com/api"

    async def send_message(self, channel: str, text: str, blocks: Optional[list] = None) -> bool:
        """Send a message to a Slack channel"""
        try:
            async with httpx.AsyncClient() as client:
                payload = {
                    "channel": channel,
                    "text": text
                }
                if blocks:
                    payload["blocks"] = blocks

                response = await client.post(
                    f"{self.api_base}/chat.postMessage",
                    headers={"Authorization": f"Bearer {self.bot_token}"},
                    json=payload
                )
                return response.json().get("ok", False)
        except Exception as e:
            print(f"Slack bot error: {str(e)}")
            return False

    async def upload_file(self, channel: str, file_path: str) -> bool:
        """Upload a file to Slack"""
        try:
            async with httpx.AsyncClient() as client:
                with open(file_path, 'rb') as file:
                    response = await client.post(
                        f"{self.api_base}/files.upload",
                        headers={"Authorization": f"Bearer {self.bot_token}"},
                        data={
                            "channels": channel,
                            "file": file
                        }
                    )
                return response.json().get("ok", False)
        except Exception as e:
            print(f"Slack file upload error: {str(e)}")
            return False


class TeamsBotService:
    def __init__(self, app_id: str, app_password: str):
        self.app_id = app_id
        self.app_password = app_password
        self.api_base = "https://graph.microsoft.com/v1.0"

    async def send_message(self, chat_id: str, text: str) -> bool:
        """Send a message to a Teams chat"""
        try:
            async with httpx.AsyncClient() as client:
                # Get access token
                token_response = await client.post(
                    "https://login.microsoftonline.com/common/oauth2/v2.0/token",
                    data={
                        "client_id": self.app_id,
                        "client_secret": self.app_password,
                        "grant_type": "client_credentials",
                        "scope": "https://graph.microsoft.com/.default"
                    }
                )
                token = token_response.json().get("access_token")

                # Send message
                response = await client.post(
                    f"{self.api_base}/chats/{chat_id}/messages",
                    headers={
                        "Authorization": f"Bearer {token}",
                        "Content-Type": "application/json"
                    },
                    json={"body": {"content": text}}
                )
                return response.status_code == 201
        except Exception as e:
            print(f"Teams bot error: {str(e)}")
            return False
