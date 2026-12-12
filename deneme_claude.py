"""Claude Haiku 5.5 bağlantı denemesi: bir yorumu konu ve duyguya göre etiketler."""
import os, sys, time
from typing import Literal
from pydantic import BaseModel
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from analiz.llm import claude_json_iste

class Etiket(BaseModel):
    konu: str
    duygu: Literal["olumlu", "olumsuz", "notr"]

if not os.getenv("ANTHROPIC_API_KEY"):
    sys.exit(".env'de ANTHROPIC_API_KEY yok")
yorum = "Termos sıcağı iyi tutuyor ama kargodan ezik geldi, kapağı da biraz sızdırıyor."
t = time.time()
sonuc = claude_json_iste(f"Bu yorumdaki her konuyu ve duygusunu çıkar:\n{yorum}", list[Etiket])
print(f"{time.time()-t:.1f} sn")
for e in sonuc:
    print("-", e.konu, "→", e.duygu)
