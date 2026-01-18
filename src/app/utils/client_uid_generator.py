import uuid
import base64
import re

def generate_client_uid(max_len=30):
    raw = base64.urlsafe_b64encode(uuid.uuid4().bytes).decode()
    # remove non-alphanumeric characters
    uid = re.sub(r'[^A-Za-z0-9]', '', raw)

    return uid[:max_len]