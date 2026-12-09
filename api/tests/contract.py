"""I2: a scripted decision in the contract of the intervention call (tests only)."""

import json

HEAD = {
    "intentions": ["question_cours"],
    "reponse": "repondre",
    "reprise": "auto",
    "actions": [],
}


def decided(old: dict | None = None, **fields) -> str:
    """The JSON of a decision: the head of I2, then the answer. A dict written for the contract
    before I2 is read as such: no restated question nor welcome (both gone), its text `reprise`
    is the `transition`, `suite` « reecrire » is the resume « replanifier »."""
    out = dict(HEAD)
    for key, value in (old or {}).items():
        if key in ("reformule", "accueil"):
            continue
        if key == "reprise" and value not in ("auto", "attendre", "hold", "replanifier"):
            out["transition"] = value
        elif key == "suite":
            if value == "reecrire":
                out["reprise"] = "replanifier"
        else:
            out[key] = value
    out |= fields
    # the order of the prompt: the decision, `forme`, `dit`, then `pedagogie` and the rest
    order = ["intentions", "reponse", "reprise", "actions", "forme", "dit", "pedagogie"]
    out.setdefault("pedagogie", "directe")
    out = {k: out[k] for k in order if k in out} | {k: v for k, v in out.items() if k not in order}
    return json.dumps(out, ensure_ascii=False)
