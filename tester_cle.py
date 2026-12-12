# Teste ta clé Anthropic (ou OpenAI) avec une toute petite question et explique le résultat.
import json, os, sys, urllib.request, urllib.error
from pathlib import Path
ICI = Path(__file__).resolve().parent

def lire(nom, debut):
    f = ICI / nom
    if f.exists():
        l = f.read_text(encoding="utf8").strip().splitlines()
        if l and l[0].strip().startswith(debut): return l[0].strip()
    return ""

cle = os.environ.get("ANTHROPIC_API_KEY") or lire("cle-anthropic.txt", "sk-ant-")
four = "Anthropic"
if not cle:
    cle = os.environ.get("OPENAI_API_KEY") or lire("cle-openai.txt", "sk-")
    four = "OpenAI"
if not cle:
    sys.exit("Aucune clé trouvée. Ouvre cle-anthropic.txt, colle ta clé à la place du texte, enregistre, puis relance.")
modele = ""
m = ICI / "modele.txt"
if m.exists() and m.read_text(encoding="utf8").strip(): modele = m.read_text(encoding="utf8").strip().splitlines()[0].strip()
if four == "Anthropic" and not modele.lower().startswith("claude"): modele = "claude-sonnet-5-5"
if four == "OpenAI" and not modele: modele = "gpt-4o-mini"
print("Fournisseur :", four, "| modèle :", modele, "| clé :", cle[:11] + "…", "(%d caractères)" % len(cle))
if four == "Anthropic":
    req = urllib.request.Request(os.environ.get("ANTHROPIC_URL", "https://api.anthropic.com/v1/messages"),
        data=json.dumps({"model": modele, "max_tokens": 30, "messages": [{"role": "user", "content": "Réponds seulement : bonjour"}]}).encode(),
        headers={"Content-Type": "application/json", "x-api-key": cle, "anthropic-version": "2023-06-01"})
else:
    req = urllib.request.Request(os.environ.get("OPENAI_URL", "https://api.openai.com/v1/chat/completions"),
        data=json.dumps({"model": modele, "max_tokens": 30, "messages": [{"role": "user", "content": "Réponds seulement : bonjour"}]}).encode(),
        headers={"Content-Type": "application/json", "Authorization": "Bearer " + cle})
try:
    with urllib.request.urlopen(req, timeout=60) as r:
        d = json.loads(r.read().decode("utf8"))
    rep = "".join(b.get("text", "") for b in d.get("content", [])) if four == "Anthropic" else d["choices"][0]["message"]["content"]
    print("\nRÉSULTAT : LA CLÉ FONCTIONNE. Réponse reçue :", rep.strip())
except urllib.error.HTTPError as e:
    try: det = json.loads(e.read().decode("utf8"))["error"]["message"]
    except Exception: det = "(pas de détail)"
    print("\nRÉSULTAT : ÉCHEC (code %d)\nMessage du fournisseur :" % e.code, det)
    print({401: "-> La clé n'est pas acceptée : elle est fausse, révoquée, ou ce n'est pas une clé API (un abonnement à l'application Claude ne donne pas de clé API). Crée une clé dans la console développeur, section API keys.",
           400: "-> Si le message parle de crédit : recharge ton compte dans la facturation (Billing). Sinon, vérifie le nom du modèle dans modele.txt.",
           403: "-> Cette clé n'a pas le droit d'utiliser ce service. Crée une clé API dans la console développeur.",
           404: "-> Le modèle écrit dans modele.txt n'existe pas pour ton compte. Essaie claude-haiku-5-5 ou claude-sonnet-5-5.",
           429: "-> Trop de demandes ou limite atteinte. Attends un peu ou vérifie ton crédit."}.get(e.code, "-> Erreur inattendue : envoie une photo de ce message."))
except Exception as e:
    print("\nRÉSULTAT : impossible de joindre le serveur (%s). Vérifie ta connexion internet." % e)
