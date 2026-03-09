# analyzers/email_analyzer.py — DV Inspector v4
# Analyzes .eml and .msg email files
import email
import email.policy
import os
import re
from analyzers.base_analyzer import BaseAnalyzer, AnalysisResult, Finding

URL_RE    = re.compile(r'https?://[^\s<>"\']+', re.I)
EMAIL_RE  = re.compile(r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+')
IP_RE     = re.compile(r'\b(?:\d{1,3}\.){3}\d{1,3}\b')
SUSP_HDR  = ['x-mailer','x-originating-ip','x-forwarded-to','x-spam','received-spf',
             'dkim-signature','authentication-results']

class EmailAnalyzer(BaseAnalyzer):
    def analyze(self) -> AnalysisResult:
        result = AnalysisResult(file_type='email')
        try:
            with open(self.filepath, 'rb') as f:
                msg = email.message_from_binary_file(f, policy=email.policy.default)

            # ── Headers ──────────────────────────────────────────────────
            subject  = str(msg.get('Subject',''))
            sender   = str(msg.get('From',''))
            receiver = str(msg.get('To',''))
            date     = str(msg.get('Date',''))
            reply_to = str(msg.get('Reply-To',''))
            msg_id   = str(msg.get('Message-ID',''))
            xmailer  = str(msg.get('X-Mailer',''))
            orig_ip  = str(msg.get('X-Originating-IP',''))

            result.metadata = {
                'Subject': subject, 'From': sender, 'To': receiver,
                'Date': date, 'Reply-To': reply_to,
                'Message-ID': msg_id, 'X-Mailer': xmailer,
            }
            result.has_metadata = True

            result.findings.append(Finding('info','metadata',
                f'Email: {subject[:60]}',
                f'De: {sender} → Para: {receiver}',
                f'Fecha: {date}\nReply-To: {reply_to}\nX-Mailer: {xmailer}'))

            # Reply-To ≠ From = phishing indicator
            if reply_to and reply_to not in sender:
                result.findings.append(Finding('critical','suspicious',
                    '⚠ Reply-To diferente al remitente (posible phishing)',
                    'Headers',
                    f'From: {sender}\nReply-To: {reply_to}\n\nEsto es una táctica común de phishing.'))

            if orig_ip:
                result.findings.append(Finding('warning','metadata',
                    f'IP de origen: {orig_ip}', 'X-Originating-IP',
                    f'El email fue enviado desde la IP: {orig_ip}'))

            # ── Received chain ────────────────────────────────────────────
            received = msg.get_all('Received') or []
            ips_found = []
            for r in received:
                for ip in IP_RE.findall(str(r)):
                    if not ip.startswith(('127.','10.','192.168.','172.')):
                        ips_found.append(ip)
            if ips_found:
                result.findings.append(Finding('info','metadata',
                    f'{len(ips_found)} IP(s) públicas en cadena Received',
                    'Headers Received',
                    'IPs detectadas:\n' + '\n'.join(set(ips_found))))

            # ── Body ──────────────────────────────────────────────────────
            body_text = ''
            body_html = ''
            attachments = []

            for part in msg.walk():
                ct = part.get_content_type()
                disp = str(part.get('Content-Disposition',''))
                if ct == 'text/plain' and 'attachment' not in disp:
                    try: body_text += part.get_content() or ''
                    except: pass
                elif ct == 'text/html' and 'attachment' not in disp:
                    try: body_html += str(part.get_payload(decode=True) or b'', 'utf-8', errors='ignore')
                    except: pass
                elif 'attachment' in disp or part.get_filename():
                    fname = part.get_filename() or 'unnamed'
                    attachments.append((fname, ct))

            # URLs in body
            all_body = body_text + body_html
            urls = list(set(URL_RE.findall(all_body)))
            suspicious_urls = [u for u in urls if any(x in u.lower() for x in
                ['bit.ly','tinyurl','t.co','goo.gl','ow.ly','click','redirect','login','verify','account','secure','update'])]

            if urls:
                result.has_external_links = True
                result.findings.append(Finding('warning','embedded',
                    f'{len(urls)} URL(s) en el cuerpo del email',
                    'Body',
                    'URLs encontradas:\n' + '\n'.join(urls[:20])))

            if suspicious_urls:
                result.findings.append(Finding('critical','suspicious',
                    f'⚠ {len(suspicious_urls)} URL(s) sospechosas (posible phishing)',
                    'Body',
                    'URLs sospechosas:\n' + '\n'.join(suspicious_urls)))

            # Attachments
            DANGEROUS_EXT = {'.exe','.bat','.ps1','.vbs','.js','.jar','.scr','.pif','.com','.cmd'}
            for fname, ct in attachments:
                ext = os.path.splitext(fname)[1].lower()
                sev = 'critical' if ext in DANGEROUS_EXT else 'warning'
                result.findings.append(Finding(sev, 'embedded',
                    f'Adjunto: {fname}',
                    'Attachment',
                    f'Nombre: {fname}\nTipo MIME: {ct}\n'
                    + ('⚠ Extensión peligrosa detectada!' if ext in DANGEROUS_EXT else '')))

            if attachments:
                result.embedded_objects_count = len(attachments)

            # Sensitive keywords in body
            KEYWORDS = ['password','contraseña','passwd','token','api_key','secret',
                        'credential','login','verify','account','suspended','urgent','click here']
            found_kw = [kw for kw in KEYWORDS if kw in all_body.lower()]
            if found_kw:
                result.sensitive_keywords_count = len(found_kw)
                result.findings.append(Finding('warning','suspicious',
                    f'{len(found_kw)} keyword(s) sensibles en el cuerpo',
                    'Body',
                    'Keywords: ' + ', '.join(found_kw)))

            # HTML with hidden elements
            if '<style' in body_html.lower() and 'display:none' in body_html.lower():
                result.has_hidden_text = True
                result.findings.append(Finding('critical','hidden',
                    '⚠ Contenido oculto detectado en HTML',
                    'Body HTML',
                    'Se detectó CSS display:none — contenido invisible para el usuario.'))

            result.success = True
        except Exception as e:
            result.error = str(e)
        return result
