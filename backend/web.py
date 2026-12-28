import json, os, webbrowser
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from dotenv import load_dotenv
from openai import OpenAI, APIError
from personality import SYSTEM_PROMPT, opening_message

ROOT = Path(__file__).resolve().parent
prompt = '\n'.join(line for line in SYSTEM_PROMPT.splitlines() if 'ترمینال' not in line and 'اینجا بنویسید' not in line)
prompt += '\nدر صفحهٔ اول سایت گفتگو می‌کنید. برای نمایش نمونه بگویید بالای صفحه روی «دفتر تیم» و سپس کنار سارا روی «مقایسه دو ایده» بزنید. پیام‌ها و وظایف دفتر و چت همگام نیستند.'

class Page(BaseHTTPRequestHandler):
    def send(self, data, code=200, mime='application/json'):
        if not isinstance(data, bytes):
            data = json.dumps(data).encode()
        self.send_response(code)
        self.send_header('Content-Type', mime+'; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Frame-Options','DENY')
        self.send_header('Content-Length',str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.headers.get('Host') != host:
            return self.send({},403)
        if self.path == '/hello':
            return self.send(opening_message())
        file = {'/':'home.html','/office':'Dayroom.html'}.get(self.path)
        if not file or not (ROOT/file).is_file():
            return self.send({},404)
        self.send((ROOT/file).read_bytes(),mime='text/html')

    def do_POST(self):
        if (self.path != '/chat' or self.headers.get('Host') != host or
            self.headers.get('Origin') != 'http://'+host or self.headers.get('Content-Type') != 'application/json'):
            return self.send({},403)
        try:
            size = int(self.headers.get('Content-Length','0'))
            if not 0 < size <= 120000:
                raise ValueError
            texts = json.loads(self.rfile.read(size))
            if not isinstance(texts,list) or not texts or len(texts)%2 or not all(isinstance(t,str) for t in texts):
                raise ValueError
            messages = [{'role':'system','content':prompt},{'role':'assistant','content':opening_message()}]
            messages.extend({'role':'assistant' if i%2 else 'user','content':t} for i,t in enumerate(texts[-21:]))
            result = client.chat.completions.create(model=model,messages=messages)
            answer = (result.choices[0].message.content or '').strip()
            if answer:
                return self.send(answer)
        except (ValueError,IndexError,APIError) as exc:
            print(type(exc).__name__,getattr(exc,'status_code',''))
        self.send('پاسخی نرسید. اتصال و اعتبار حساب رو بررسی کنید و دوباره بفرستید.',502)

if __name__=='__main__':
    load_dotenv(ROOT/'.env')
    key,url,model = [os.getenv('GAPGPT_'+k,'').strip() for k in ('API_KEY','BASE_URL','MODEL')]
    if not all((key,url,model)):
        raise SystemExit('تنظیمات .env کامل نیست')
    client = OpenAI(api_key=key,base_url=url,timeout=45,max_retries=0)
    with ThreadingHTTPServer(('127.0.0.1',8765),Page) as server:
        host='127.0.0.1:8765'
        print('http://'+host,flush=True)
        webbrowser.open('http://'+host)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
