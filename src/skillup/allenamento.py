"""Allenamento: un ESAMINATORE scrive le domande, un VALUTATORE separato corregge.

I due non si conoscono: prompt diversi, e il valutatore cerca da solo i passaggi, quindi
non si fida di ciò che l'esaminatore pensa sia «giusto». Sola lettura: niente viene salvato
nell'indice (errore da evitare del PDF: soluzioni e risposte dei quiz non vanno fra i chunk).
"""

from sqlalchemy.ext.asyncio import AsyncSession

from skillup import llm
from skillup.config import settings
from skillup.log import traccia
from skillup.prompts import prompt
from skillup.rag import Passaggio, cerca
from skillup.schemas import Fonte, QuizGenerato, Valutazione, VotoRisposta


def _contesto(passaggi: list[Passaggio]) -> str:
    return "\n\n".join(
        f"[{p.numero}] {p.chunk.pagina} › {p.chunk.titolo}\n"
        f"LINK: {p.chunk.link}\n{p.chunk.testo}"
        for p in passaggi
    )


async def genera_quiz(
    s: AsyncSession, argomento: str, corso_id: str | None = None, n: int = 3
) -> QuizGenerato:
    """L'esaminatore: domande a risposta multipla, ognuna con la pagina da cui nasce."""
    passaggi = await cerca(s, argomento, corso_id, k=6)
    if not passaggi or passaggi[0].similarita < settings.soglia_similarita:
        traccia("allenamento.nessun_materiale", argomento=argomento)
        return QuizGenerato(domande=[])
    messaggi = [
        {"role": "system", "content": prompt("esaminatore")},
        {
            "role": "user",
            "content": f"PASSAGGI:\n{_contesto(passaggi)}\n\n"
            f"ARGOMENTO: {argomento}\nNUMERO DI DOMANDE: {n}",
        },
    ]
    quiz = await llm.strutturato(messaggi, QuizGenerato)
    # verifica dal codice: via le domande con un link che non è tra i passaggi recuperati
    validi = {p.chunk.link for p in passaggi}
    domande = [d for d in quiz.domande if d.link in validi][:n]
    traccia(
        "allenamento.quiz",
        valide=len(domande),
        scartate=len(quiz.domande) - len(domande),
    )
    return QuizGenerato(domande=domande)


async def valuta_risposta(
    s: AsyncSession, domanda: str, risposta: str, corso_id: str | None = None
) -> Valutazione:
    """Il valutatore: cerca da solo i passaggi, poi vota la risposta dello studente."""
    passaggi = await cerca(s, domanda, corso_id, k=4)
    if not passaggi or passaggi[0].similarita < settings.soglia_similarita:
        return Valutazione(
            voto=None,
            feedback="Nel materiale dei corsi non trovo abbastanza per valutare questa risposta.",
            da_ripassare=[],
        )
    messaggi = [
        {"role": "system", "content": prompt("valutatore")},
        {
            "role": "user",
            "content": f"PASSAGGI:\n{_contesto(passaggi)}\n\nDOMANDA: {domanda}\n\n"
            f"RISPOSTA DELLO STUDENTE: {risposta}",
        },
    ]
    v = await llm.strutturato(messaggi, VotoRisposta)
    ripassa: dict[str, Fonte] = {}
    if (
        v.voto < 1
    ):  # un buco: indica allo studente le pagine da rileggere (le sceglie il codice)
        for p in passaggi[:2]:
            c = p.chunk
            ripassa.setdefault(
                c.link,
                Fonte(pagina=c.pagina, sezione=c.sezione, link=c.link, file=c.file),
            )
    traccia("allenamento.valutazione", voto=v.voto)
    return Valutazione(
        voto=v.voto, feedback=v.feedback, da_ripassare=list(ripassa.values())
    )


def _gift(testo: str) -> str:
    """Nel formato GIFT di Moodle questi caratteri hanno un significato: vanno protetti."""
    for c in "\\~=#{}:":
        testo = testo.replace(c, "\\" + c)
    return " ".join(testo.split())


def in_gift(quiz: QuizGenerato) -> str:
    """Il quiz come testo GIFT: Moodle lo importa dalla banca delle domande."""
    blocchi: list[str] = []
    for i, d in enumerate(quiz.domande, start=1):
        righe = [f"::Q{i}::{_gift(d.domanda)} {{"]
        for k, opzione in enumerate(d.opzioni):
            righe.append(("=" if k == d.indice_corretta else "~") + _gift(opzione))
        righe.append(f"####{_gift(d.spiegazione)}")
        righe.append("}")
        blocchi.append("\n".join(righe))
    return "\n\n".join(blocchi) + "\n"
