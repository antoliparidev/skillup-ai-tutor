"""L'allenamento con un modello finto: si verificano le regole, non la qualità delle domande."""

from typing import Any

import pytest
from pydantic import ValidationError

from skillup import allenamento, llm
from skillup.models import Chunk
from skillup.rag import Passaggio
from skillup.schemas import DomandaQuiz, QuizGenerato, VotoRisposta


def _passaggio(n: int, similarita: float) -> Passaggio:
    c = Chunk(
        corso_id="99",
        corso="C",
        sezione="S",
        pagina=f"P{n}",
        titolo="T",
        link=f"https://x/{n}",
        file=f"f{n}.md",
        testo="testo",
    )
    return Passaggio(n, c, similarita)


def _domanda(link: str = "https://x/1", corretta: int = 1) -> DomandaQuiz:
    return DomandaQuiz(
        domanda="Cosa fa lo stage finale?",
        opzioni=["a", "b", "c"],
        indice_corretta=corretta,
        spiegazione="Perché sì.",
        link=link,
    )


@pytest.fixture
def finto(monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    stato: dict[str, Any] = {"passaggi": [], "risposta": None, "chiamate_llm": 0}

    async def cerca(*_: Any, **__: Any) -> list[Passaggio]:
        return list(stato["passaggi"])

    async def strutturato(*_: Any, **__: Any) -> Any:
        stato["chiamate_llm"] += 1
        return stato["risposta"]

    monkeypatch.setattr(allenamento, "cerca", cerca)
    monkeypatch.setattr(llm, "strutturato", strutturato)
    monkeypatch.setattr(allenamento, "prompt", lambda _: "prompt di prova")
    return stato


def test_indice_fuori_dalle_opzioni_e_rifiutato() -> None:
    with pytest.raises(ValidationError):
        _domanda(corretta=5)


def test_gift_marca_la_corretta_e_protegge_i_caratteri() -> None:
    d = DomandaQuiz(
        domanda="Cos'è {x}?",
        opzioni=["a = b", "c", "d"],
        indice_corretta=0,
        spiegazione="ok",
        link="https://x/1",
    )
    gift = allenamento.in_gift(QuizGenerato(domande=[d]))
    assert "::Q1::Cos'è \\{x\\}? {" in gift
    assert "=a \\= b" in gift
    assert "~c" in gift


async def test_scarta_le_domande_con_link_inventato(finto: dict[str, Any]) -> None:
    finto["passaggi"] = [_passaggio(1, 0.9)]
    finto["risposta"] = QuizGenerato(
        domande=[_domanda("https://x/1"), _domanda("https://x/finto")]
    )
    quiz = await allenamento.genera_quiz(None, "docker")  # type: ignore[arg-type]
    assert [d.link for d in quiz.domande] == ["https://x/1"]


async def test_senza_materiale_nessuna_domanda(finto: dict[str, Any]) -> None:
    finto["passaggi"] = [_passaggio(1, 0.1)]
    quiz = await allenamento.genera_quiz(None, "carbonara")  # type: ignore[arg-type]
    assert quiz.domande == [] and finto["chiamate_llm"] == 0


async def test_valutatore_indica_cosa_ripassare_solo_se_manca_qualcosa(
    finto: dict[str, Any],
) -> None:
    finto["passaggi"] = [_passaggio(1, 0.9), _passaggio(2, 0.8)]
    finto["risposta"] = VotoRisposta(voto=0.5, feedback="manca un pezzo")
    parziale = await allenamento.valuta_risposta(None, "d", "r")  # type: ignore[arg-type]
    assert [f.link for f in parziale.da_ripassare] == ["https://x/1", "https://x/2"]
    finto["risposta"] = VotoRisposta(voto=1.0, feedback="bene")
    corretta = await allenamento.valuta_risposta(None, "d", "r")  # type: ignore[arg-type]
    assert corretta.da_ripassare == []


async def test_valutatore_senza_materiale_non_da_un_voto(finto: dict[str, Any]) -> None:
    finto["passaggi"] = []
    v = await allenamento.valuta_risposta(None, "d", "r")  # type: ignore[arg-type]
    assert v.voto is None and finto["chiamate_llm"] == 0
