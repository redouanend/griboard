"""AG1: the simulated agent (LLM_PROVIDER=simule: e2e tests, local runs): a written turn of
text pieces and tool calls chosen from the student's words by a few keywords. No network, no
cost; never used with a real model."""

import re

from app.providers.llm import LLMRequest, ToolCall


def heard_of(request: LLMRequest) -> str:
    last = request.messages[-1].content if request.messages else ""
    m = re.search(r"<eleve>\n(.*?)\n</eleve>", last, re.S)
    return (m.group(1) if m else last).strip()


def _call(n: int, name: str, **args) -> ToolCall:
    return ToolCall(f"toolu_simule_{n}", name, args)


def simulated_turn(request: LLMRequest) -> list[str | ToolCall]:
    heard = heard_of(request)
    low = heard.lower()
    other = re.search(r"passe (?:à|a) (?:la |le |l'|les )?([a-zà-ÿ]+)", low)
    if other:
        notion = other.group(1)
        title = f"La {notion}"
        return [
            f"D'accord, on laisse ça et on passe à la {notion}. ",
            _call(
                1,
                "programme_refaire",
                titre=title,
                etapes=[f"Le sens de la {notion}", f"Poser une {notion}", "À toi"],
                garder_tableau=True,
            ),
            f"Je commence par le sens de la {notion}.",
        ]
    if "efface" in low:
        return ["D'accord, j'efface le tableau. ", _call(1, "effacer", tout=True)]
    if "pause" in low or low.startswith("attends"):
        return ["D'accord, je m'arrête. ", _call(1, "pause")]
    if "lentement" in low or "moins vite" in low:
        return [
            "D'accord, je vais plus lentement. ",
            _call(1, "vitesse", valeur="plus_lent"),
            _call(2, "reprendre", ou="etape_en_cours"),
        ]
    if "écris" in low or "au tableau" in low or "exemple" in low:
        return [
            "Je te l'écris au tableau. ",
            _call(1, "ecrire", quoi=f"Réponse à : {heard[:200]}", genre="exemple"),
        ]
    if "?" in heard:
        return [
            "Bonne question. ",
            "C'est ce qu'on fait dans cette étape. ",
            "On reprend où on en était.",
            _call(1, "reprendre", ou="etape_en_cours"),
        ]
    return ["D'accord. ", _call(1, "reprendre", ou="etape_en_cours")]
