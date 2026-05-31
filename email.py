import asyncio
from concurrent.futures import ThreadPoolExecutor
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
import smtplib
import uuid


class AsyncEmailSender:

    def __init__(self, server: str, port: int, user: str, pswd: str, tls=True):
        self.server = server
        self.port = port
        self.user = user
        self.pswd = pswd
        self.tls = tls
        # Re-use a thread pool to avoid the overhead of recreating threads
        self.executor = ThreadPoolExecutor(max_workers=10)

    def _sync_send(self, recipients: list, msg_str: str) -> None:
        """Internal synchronous worker executed inside the thread pool."""
        with smtplib.SMTP(self.server, self.port) as client:
            if self.tls:
                client.starttls()
            client.login(self.user, self.pswd)
            client.sendmail(self.user, recipients, msg_str)

    async def send_email(
        self,
        to_res: list,
        subj: str,
        html: str,
        cc: list = None,
        bcc: list = None,
        reply_to_id: str = None,
    ) -> str:
        """Asynchronously dispatches emails using standard smtplib + Threading."""
        cc, bcc = cc or [], bcc or []

        # 1. Build MIME Structure
        msg = MIMEMultipart("alternative")
        msg["From"] = self.user
        msg["To"] = ", ".join(to_res)
        msg["Subject"] = (
            f"Re: {subj}"
            if reply_to_id and not subj.lower().startswith("re:")
            else subj
        )

        if cc:
            msg["Cc"] = ", ".join(cc)

        # Unique ID & Threading configuration
        domain = self.user.split("@")[-1]
        msg_id = f"<{uuid.uuid4()}@{domain}>"
        msg["Message-ID"] = msg_id

        if reply_to_id:
            p_id = (
                reply_to_id
                if reply_to_id.startswith("<")
                else f"<{reply_to_id}>"
            )
            msg["In-Reply-To"] = msg["References"] = p_id

        msg.attach(MIMEText(html, "html"))
        recipients = to_res + cc + bcc

        # 2. Offload the blocking SMTP call to the executor loop
        loop = asyncio.get_running_loop()
        await loop.run_in_executor(
            self.executor, self._sync_send, recipients, msg.as_string()
        )

        return msg_id


# async def main():
#     # Setup sender
#     mailer = AsyncEmailSender(
#         "smtp.gmail.com", 587, "your_email@gmail.com", "your_app_password"
#     )

#     # Queue up multiple email tasks to run at the same time
#     tasks = [
#         mailer.send_email(
#             ["user1@domain.com"], "Thread Check", "<h1>Hello 1</h1>"
#         ),
#         mailer.send_email(
#             ["user2@domain.com"], "Thread Check", "<h1>Hello 2</h1>"
#         ),
#         mailer.send_email(
#             ["user3@domain.com"], "Thread Check", "<h1>Hello 3</h1>"
#         ),
#     ]

#     # Execute all tasks simultaneously
#     sent_ids = await asyncio.gather(*tasks)
#     print("All emails sent out in parallel! Message IDs:", sent_ids)


# if __name__ == "__main__":
#     asyncio.run(main())