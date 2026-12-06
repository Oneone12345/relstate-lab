"""本地 Ollama 后端（OpenAI 兼容端点会吞掉 content，因为 qwen3.5 默认思考）。

用 Ollama 原生 /api/chat，并显式 `think: false`。
不依赖 llmexp.adapter 的 think 参数（它在 Ollama 上无效）。

用法：
    from probe.backend_local import LocalBackend
    b = LocalBackend("qwen3.5:9b")
    b.complete(system, [{"role":"user","content":q}], temperature=0.7, max_tokens=300)
"""
import json
import urllib.request


class LocalBackend:
    name = "ollama"

    def __init__(self, model="qwen3.5:9b", host="http://127.0.0.1:11434",
                 think=False, timeout=300):
        self.model = model
        self.host = host.rstrip("/")
        self.think = think
        self.timeout = timeout
        self.base_url = self.host

    def complete(self, system, messages, temperature=0.7, max_tokens=300):
        msgs = [{"role": "system", "content": system}] + messages
        payload = {
            "model": self.model,
            "messages": msgs,
            "stream": False,
            "think": self.think,
            "options": {"temperature": temperature, "num_predict": max_tokens},
        }
        req = urllib.request.Request(
            f"{self.host}/api/chat",
            data=json.dumps(payload).encode(),
            headers={"Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as r:
                d = json.loads(r.read())
        except Exception as e:
            raise RuntimeError(f"local backend error: {type(e).__name__}: {e}") from e
        return ((d.get("message") or {}).get("content") or "").strip()

    def ping(self):
        return self.complete("你是助手。", [{"role": "user", "content": "回复：好"}],
                             temperature=0.1, max_tokens=16)
