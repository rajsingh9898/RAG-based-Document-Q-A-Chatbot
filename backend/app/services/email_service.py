import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
from typing import List, Optional
import os

class EmailService:
    def __init__(self, smtp_server: str, smtp_port: int, email: str, password: str):
        self.smtp_server = smtp_server
        self.smtp_port = smtp_port
        self.email = email
        self.password = password

    async def send_email(
        self,
        to_email: str,
        subject: str,
        body: str,
        attachments: Optional[List[str]] = None
    ) -> bool:
        """Send an email with optional attachments"""
        try:
            msg = MIMEMultipart()
            msg['From'] = self.email
            msg['To'] = to_email
            msg['Subject'] = subject

            msg.attach(MIMEText(body, 'plain'))

            if attachments:
                for file_path in attachments:
                    if os.path.exists(file_path):
                        with open(file_path, 'rb') as file:
                            part = MIMEBase('application', 'octet-stream')
                            part.set_payload(file.read())
                            encoders.encode_base64(part)
                            part.add_header(
                                'Content-Disposition',
                                f'attachment; filename= {os.path.basename(file_path)}'
                            )
                            msg.attach(part)

            with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
                server.starttls()
                server.login(self.email, self.password)
                server.send_message(msg)

            return True
        except Exception as e:
            print(f"Error sending email: {str(e)}")
            return False

    async def send_document_upload_notification(
        self,
        to_email: str,
        document_name: str,
        document_id: str
    ) -> bool:
        """Send notification when document is uploaded"""
        subject = "Document Upload Successful"
        body = f"""
Your document has been successfully uploaded to RAG Document Q&A Chatbot.

Document: {document_name}
Document ID: {document_id}

You can now chat with your document using the chat interface.
"""
        return await self.send_email(to_email, subject, body)

    async def send_export_notification(
        self,
        to_email: str,
        export_type: str,
        conversation_id: str
    ) -> bool:
        """Send notification when conversation is exported"""
        subject = f"Conversation Export ({export_type})"
        body = f"""
Your conversation has been successfully exported.

Export Type: {export_type}
Conversation ID: {conversation_id}

The file has been attached to this email.
"""
        return await self.send_email(to_email, subject, body)
