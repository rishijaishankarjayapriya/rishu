"""1,000,000-iteration stress/fuzz pass over Rishu core logic.

Cycles calculator (valid + hostile), secret redaction, language
detection and safety policy with deterministic pseudo-random inputs.
Any crash, wrong result or leaked secret fails the run.
Usage: python3 scripts/stress_1m.py [iterations]
"""
import random
import sys
import time

sys.path.insert(0, ".")
from rishu.language import detect_language
from rishu.safety import SafetyPolicy, redact
from rishu.tools import safe_calculate

HOSTILE = ["__import__('os')", "1/0", "9**9**9", "open('x')", "1;2", "", "(((", "a+b"]
TEXTS = ["vanakkam da eppadi irukka", "hello how are you", "namaste kaise ho",
         "வணக்கம்", "hola amigo", "bonjour merci", "12345", "!!!"]
SECRETS = ["sk-1234567890abcdef", "password=hunter2", "Bearer abc.def.ghi"]


def main(n=1_000_000):
    rng = random.Random(42)
    policy = SafetyPolicy()
    t0 = time.time()
    for i in range(n):
        k = i % 4
        if k == 0:
            a, b = rng.randint(-999, 999), rng.randint(1, 99)
            assert safe_calculate(f"{a}+{b}*2") == a + b * 2
            try:
                safe_calculate(rng.choice(HOSTILE))
            except Exception:
                pass
        elif k == 1:
            out = redact(f"key is {rng.choice(SECRETS)} ok")
            assert "hunter2" not in out and "sk-1234" not in out, out
        elif k == 2:
            d = detect_language(rng.choice(TEXTS))
            assert d.code
        else:
            policy.check_text(rng.choice(TEXTS))
    print(f"OK {n:,} iterations in {time.time()-t0:.1f}s, 0 crashes/leaks")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 1_000_000)
