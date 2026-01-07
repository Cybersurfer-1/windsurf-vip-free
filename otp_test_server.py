import os
import random
import smtplib
import string
import threading
from dataclasses import dataclass
from email.message import EmailMessage
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Dict, Optional
from urllib.parse import parse_qs, urlencode, urlparse


@dataclass
class SmtpConfig:
    host: str
    port: int
    username: Optional[str]
    password: Optional[str]
    use_tls: bool
    from_addr: str


class OtpStore:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._codes: Dict[str, str] = {}

    def set_code(self, email: str, code: str) -> None:
        with self._lock:
            self._codes[email.lower()] = code

    def get_code(self, email: str) -> Optional[str]:
        with self._lock:
            return self._codes.get(email.lower())

    def pop_code(self, email: str) -> Optional[str]:
        with self._lock:
            return self._codes.pop(email.lower(), None)


def _random_code(length: int = 6) -> str:
    return "".join(random.choice(string.digits) for _ in range(length))


def _get_fixed_code_from_env() -> Optional[str]:
    code = (os.environ.get("OTP_FIXED_CODE") or "").strip()
    if not code:
        return None
    if len(code) == 6 and code.isdigit():
        return code
    return None


def _load_smtp_config_from_env() -> Optional[SmtpConfig]:
    host = os.environ.get("OTP_SMTP_HOST")
    if not host:
        return None

    port_str = os.environ.get("OTP_SMTP_PORT", "587")
    try:
        port = int(port_str)
    except ValueError:
        port = 587

    username = os.environ.get("OTP_SMTP_USER") or None
    password = os.environ.get("OTP_SMTP_PASS") or None
    use_tls = os.environ.get("OTP_SMTP_TLS", "1").strip() not in ("0", "false", "False")
    from_addr = os.environ.get("OTP_SMTP_FROM") or (username or "no-reply@example.test")

    return SmtpConfig(
        host=host,
        port=port,
        username=username,
        password=password,
        use_tls=use_tls,
        from_addr=from_addr,
    )


def _send_otp_email_smtp(cfg: SmtpConfig, to_addr: str, code: str) -> None:
    msg = EmailMessage()
    msg["Subject"] = "Your verification code"
    msg["From"] = cfg.from_addr
    msg["To"] = to_addr
    msg.set_content(f"Your verification code is: {code}\n")

    with smtplib.SMTP(cfg.host, cfg.port, timeout=20) as smtp:
        if cfg.use_tls:
            smtp.starttls()
        if cfg.username and cfg.password:
            smtp.login(cfg.username, cfg.password)
        smtp.send_message(msg)


def _html_page(title: str, body: str) -> bytes:
    return (
        "<!doctype html>"
        "<html><head><meta charset='utf-8'/>"
        "<meta name='viewport' content='width=device-width, initial-scale=1'/>"
        f"<title>{title}</title>"
        "<style>"
        "body{font-family:system-ui,-apple-system,Segoe UI,Roboto,Helvetica,Arial; background:#f7f4ef; margin:0;}"
        ".card{max-width:520px;margin:80px auto;background:#fff;border:1px solid rgba(0,0,0,.12);border-radius:12px;padding:28px;}"
        ".row{display:flex;gap:10px;justify-content:space-between;}"
        ".otp{width:46px;height:46px;font-size:22px;text-align:center;border-radius:10px;border:1px solid rgba(0,0,0,.2);background:rgba(0,0,0,.03);}"
        "button{width:100%;margin-top:16px;height:44px;font-size:16px;border-radius:8px;border:0;background:#7de5d4;color:#111;font-weight:600;}"
        "button:disabled{opacity:.35;cursor:not-allowed;}"
        "input[type=email]{width:100%;height:44px;padding:0 12px;border-radius:10px;border:1px solid rgba(0,0,0,.2);font-size:16px;}"
        "</style></head><body>"
        f"{body}"
        "</body></html>"
    ).encode("utf-8")


def _register_page() -> bytes:
    body = (
        "<div class='card'>"
        "<h2>Sign up</h2>"
        "<form method='POST' action='/account/register'>"
        "<label>Email</label><br/>"
        "<input name='email' type='email' required autocomplete='email'/>"
        "<button type='submit'>Send verification code</button>"
        "</form>"
        "</div>"
    )
    return _html_page("Register", body)


def _verify_page(email: str) -> bytes:
    body = (
        "<main class='h-full'>"
        "<div class='card'>"
        "<form class='w-full' method='POST' action='/account/verify'>"
        "<input type='hidden' name='email' value='" + email.replace("\"", "") + "'/>"
        "<input type='hidden' name='otpCode' value=''/>"
        "<h2 class='subheading2 mb-4 text-center text-sk-black'>Check your inbox</h2>"
        "<p class='body3 text-center tracking-tight text-sk-black'>Enter the verification code sent to "
        "<span class='font-medium'>" + email.replace("\"", "") + "</span></p>"
        "<div class='row' id='otpRow'>"
        "<input maxlength='1' class='otp' pattern='[A-Za-z0-9]' autocapitalize='characters' type='text' value=''/>"
        "<input maxlength='1' class='otp' pattern='[A-Za-z0-9]' autocapitalize='characters' type='text' value=''/>"
        "<input maxlength='1' class='otp' pattern='[A-Za-z0-9]' autocapitalize='characters' type='text' value=''/>"
        "<input maxlength='1' class='otp' pattern='[A-Za-z0-9]' autocapitalize='characters' type='text' value=''/>"
        "<input maxlength='1' class='otp' pattern='[A-Za-z0-9]' autocapitalize='characters' type='text' value=''/>"
        "<input maxlength='1' class='otp' pattern='[A-Za-z0-9]' autocapitalize='characters' type='text' value=''/>"
        "</div>"
        "<button id='submitBtn' disabled type='submit'>Create account</button>"
        "<p style='color:rgba(0,0,0,.6)'>Check your spam folder if you can't find it in your inbox.</p>"
        "</form>"
        "</div>"
        "</main>"
        "<script>"
        "(function(){"
        "  const row=document.getElementById('otpRow');"
        "  const inputs=[...row.querySelectorAll(\"input[maxlength='1']\")];"
        "  const btn=document.getElementById('submitBtn');"
        "  const hidden=document.querySelector('input[name=otpCode]');"
        "  function recompute(){"
        "    const val=inputs.map(i=>(i.value||'').trim()).join('');"
        "    hidden.value=val;"
        "    btn.disabled = (val.length!==6);"
        "  }"
        "  inputs.forEach((inp,idx)=>{"
        "    inp.addEventListener('input',()=>{"
        "      inp.value=(inp.value||'').slice(-1);"
        "      recompute();"
        "      if(inp.value && idx<inputs.length-1){inputs[idx+1].focus();}"
        "    });"
        "    inp.addEventListener('keydown',(e)=>{"
        "      if(e.key==='Backspace' && !inp.value && idx>0){inputs[idx-1].focus();}"
        "    });"
        "    inp.addEventListener('paste',(e)=>{"
        "      const t=(e.clipboardData||window.clipboardData).getData('text')||'';"
        "      const digits=t.replace(/\s+/g,'').slice(0,6).split('');"
        "      if(digits.length){"
        "        e.preventDefault();"
        "        for(let i=0;i<inputs.length;i++){inputs[i].value=digits[i]||'';}"
        "        recompute();"
        "        inputs[Math.min(digits.length,inputs.length)-1].focus();"
        "      }"
        "    });"
        "  });"
        "  inputs[0].focus();"
        "})();"
        "</script>"
    )
    return _html_page("Verify", body)


def _profile_page(email: str) -> bytes:
    safe = email.replace("<", "&lt;").replace(">", "&gt;")
    body = (
        "<div class='card'>"
        "<h2>Profile</h2>"
        f"<p>Signed in as <strong>{safe}</strong></p>"
        "</div>"
    )
    return _html_page("Profile", body)


class OtpTestHandler(BaseHTTPRequestHandler):
    server_version = "OtpTestServer/1.0"

    def _send_bytes(self, status: int, content: bytes, content_type: str = "text/html; charset=utf-8") -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def _redirect(self, location: str) -> None:
        self.send_response(HTTPStatus.SEE_OTHER)
        self.send_header("Location", location)
        self.end_headers()

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path in ("/", "/account/register"):
            self._send_bytes(HTTPStatus.OK, _register_page())
            return

        if parsed.path == "/account/verify":
            qs = parse_qs(parsed.query)
            email = (qs.get("email", [""])[0] or "").strip()
            if not email:
                self._redirect("/account/register")
                return
            self._send_bytes(HTTPStatus.OK, _verify_page(email))
            return

        if parsed.path == "/profile":
            qs = parse_qs(parsed.query)
            email = (qs.get("email", [""])[0] or "").strip()
            self._send_bytes(HTTPStatus.OK, _profile_page(email))
            return

        if parsed.path == "/__debug/last_otp":
            qs = parse_qs(parsed.query)
            email = (qs.get("email", [""])[0] or "").strip()
            code = self.server.otp_store.get_code(email) if email else None
            payload = (code or "").encode("utf-8")
            self._send_bytes(HTTPStatus.OK, payload, content_type="text/plain; charset=utf-8")
            return

        self._send_bytes(HTTPStatus.NOT_FOUND, b"Not Found", content_type="text/plain; charset=utf-8")

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        length = int(self.headers.get("Content-Length", "0") or "0")
        body = self.rfile.read(length).decode("utf-8", errors="replace")
        form = parse_qs(body)

        if parsed.path == "/account/register":
            email = (form.get("email", [""])[0] or "").strip()
            if not email:
                self._redirect("/account/register")
                return

            fixed = _get_fixed_code_from_env()
            code = fixed or _random_code(6)
            self.server.otp_store.set_code(email, code)

            smtp_cfg = self.server.smtp_config
            if smtp_cfg:
                _send_otp_email_smtp(smtp_cfg, email, code)
            else:
                print(
                    f"[otp_test_server] OTP for {email}: {code} (SMTP not configured; please manually send an email containing this 6-digit code to the inbox)"
                )

            self._redirect("/account/verify?" + urlencode({"email": email}))
            return

        if parsed.path == "/account/verify":
            email = (form.get("email", [""])[0] or "").strip()
            otp = (form.get("otpCode", [""])[0] or "").strip()
            expected = self.server.otp_store.get_code(email) if email else None

            if expected and otp == expected:
                self.server.otp_store.pop_code(email)
                self._redirect("/profile?" + urlencode({"email": email}))
                return

            content = _html_page(
                "Verify",
                "<div class='card'><h2>Invalid code</h2><p>The code is incorrect. Go back and try again.</p>"
                f"<a href='/account/verify?{urlencode({'email': email})}'>Back</a></div>",
            )
            self._send_bytes(HTTPStatus.BAD_REQUEST, content)
            return

        self._send_bytes(HTTPStatus.NOT_FOUND, b"Not Found", content_type="text/plain; charset=utf-8")


def run(host: str = "127.0.0.1", port: int = 8787) -> None:
    httpd = ThreadingHTTPServer((host, port), OtpTestHandler)
    httpd.otp_store = OtpStore()
    httpd.smtp_config = _load_smtp_config_from_env()
    print(f"[otp_test_server] listening on http://{host}:{port}")
    if httpd.smtp_config:
        print(f"[otp_test_server] SMTP enabled: {httpd.smtp_config.host}:{httpd.smtp_config.port}")
    else:
        print("[otp_test_server] SMTP not configured; OTP will be printed to console and available via /__debug/last_otp")
    httpd.serve_forever()


if __name__ == "__main__":
    run()
