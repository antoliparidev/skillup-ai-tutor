"""I contratti del servizio: cosa entra, cosa esce, cosa deve restituire il modello."""

from typing import Literal, Self

from pydantic import BaseModel, Field, model_validator

# --- chat RAG -------------------------------------------------------------------------


class DomandaChat(BaseModel):
    domanda: str = Field(min_length=3, max_length=1000)
    corso_id: str | None = Field(default=None, examples=["02_docker-devops"])


class Fonte(BaseModel):
    pagina: str
    sezione: str
    link: str
    file: str


class RispostaModello(BaseModel):
    """Quello che il modello deve compilare. I link NON li scrive lui: dà i numeri."""

    risposta: str = Field(
        description="La risposta, in italiano, basata solo sui passaggi"
    )
    fonti_usate: list[int] = Field(description="I numeri [n] dei passaggi usati")
    non_lo_so: bool = Field(description="true se i passaggi non contengono la risposta")


class RispostaChat(BaseModel):
    risposta: str
    fonti: list[Fonte]
    non_lo_so: bool
    recuperati: list[str] = Field(
        description="i file dei passaggi recuperati, per la misura"
    )
    ms: dict[str, int] = Field(description="millisecondi per passo")


# --- agente piano di studi ---------------------------------------------------------------


class RichiestaPiano(BaseModel):
    obiettivo: str = Field(min_length=5, max_length=500)


class PassoPiano(BaseModel):
    ordine: int
    titolo: str
    link: str = Field(
        description="il link della pagina, copiato dai risultati degli strumenti"
    )
    perche: str


class PianoProposto(BaseModel):
    obiettivo: str
    passi: list[PassoPiano]
    note: str = ""


class PianoOut(BaseModel):
    id: int
    stato: Literal["proposto", "approvato", "fallito"]
    motivo_fine: str
    piano: PianoProposto | None
    passi_agente: int
    token: int


# --- misura ------------------------------------------------------------------------------


class Giudizio(BaseModel):
    voto: float = Field(
        ge=0, le=1, description="1 corretta e completa, 0.5 parziale, 0 sbagliata"
    )
    motivo: str

    # --- allenamento: esaminatore e valutatore -----------------------------------------------


class DomandaQuiz(BaseModel):
    domanda: str = Field(min_length=10)
    opzioni: list[str] = Field(
        min_length=3, max_length=5, description="una sola è corretta"
    )
    indice_corretta: int = Field(
        ge=0, description="posizione della corretta in opzioni, da 0"
    )
    spiegazione: str = Field(description="perché la risposta corretta è giusta")
    link: str = Field(
        description="il link della pagina da cui nasce, copiato dai passaggi"
    )

    @model_validator(mode="after")
    def _indice_valido(self) -> Self:
        if self.indice_corretta >= len(self.opzioni):
            raise ValueError("indice_corretta fuori dalle opzioni")
        return self


class QuizGenerato(BaseModel):
    domande: list[DomandaQuiz]


class RichiestaQuiz(BaseModel):
    argomento: str = Field(min_length=3, max_length=200)
    corso_id: str | None = Field(default=None, examples=["02_docker-devops"])
    n: int = Field(default=3, ge=1, le=10)


class RichiestaValutazione(BaseModel):
    domanda: str = Field(min_length=3, max_length=1000)
    risposta: str = Field(min_length=1, max_length=2000)
    corso_id: str | None = None


class VotoRisposta(BaseModel):
    """Quello che il valutatore deve compilare."""

    voto: float = Field(ge=0, le=1, description="1 corretta, 0.5 parziale, 0 sbagliata")
    feedback: str = Field(
        description="due frasi per lo studente: cosa è giusto, cosa manca"
    )


class Valutazione(BaseModel):
    voto: float | None  # None: nel materiale non c'è abbastanza per valutare
    feedback: str
    da_ripassare: list[Fonte]
