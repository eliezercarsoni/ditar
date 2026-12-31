"""US-3.3: audio opcional dos ditados, com poda por limite de espaco. So sinais sinteticos."""
import sqlite3
import threading
import time
import wave

import numpy as np
import pytest

import audio_store
import config
import db

SR = audio_store.SAMPLE_RATE


@pytest.fixture(autouse=True)
def pasta(tmp_path, monkeypatch):
    """Nada toca nos dados reais de quem roda os testes."""
    monkeypatch.setattr(config, "CONFIG_DIR", tmp_path)
    monkeypatch.setattr(config, "CONFIG_PATH", tmp_path / "config.json")
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "history.db")
    monkeypatch.setattr(audio_store, "AUDIO_DIR", tmp_path / "audio")
    return tmp_path / "audio"


def _liga(limite_mb=500):
    config.save({**config.DEFAULTS, "save_audio": True, "audio_limit_mb": limite_mb})


def _tom(segundos=0.5):
    t = np.arange(int(segundos * SR)) / SR
    return (0.5 * np.sin(2 * np.pi * 440 * t)).astype(np.float32)


def _dita(texto, segundos=0.5):
    audio_store.save(db.add(texto), _tom(segundos))


def _historico():
    """{texto: nome do audio ou None}"""
    return {texto: audio for _ts, texto, _app, audio in db.recent()}


def _banco_antigo():
    c = sqlite3.connect(db.DB_PATH)
    c.execute("CREATE TABLE dictations "
              "(id INTEGER PRIMARY KEY AUTOINCREMENT, ts INTEGER, text TEXT, app TEXT, model TEXT)")
    c.executemany("INSERT INTO dictations (ts, text, app, model) VALUES (?, ?, ?, ?)",
                  [(100, "primeiro", "Bloco de Notas", "small"), (200, "ação", "", "medium")])
    c.commit()
    c.close()


def test_banco_antigo_migra_sem_perder_nada():
    _banco_antigo()
    antes = [(200, "ação", "", None), (100, "primeiro", "Bloco de Notas", None)]
    assert db.recent() == antes
    assert db.recent() == antes  # segunda abertura: ja migrado
    assert db.add("novo") == 3
    c = sqlite3.connect(db.DB_PATH)
    assert c.execute("SELECT id, model FROM dictations ORDER BY id").fetchall()[:2] == [(1, "small"), (2, "medium")]
    c.close()


def test_banco_antigo_recebe_audio():
    _banco_antigo()
    _liga()
    _dita("novo")
    assert _historico()["novo"] in audio_store.available()
    assert _historico()["primeiro"] is None


def test_desligado_por_padrao(pasta):
    _dita("sem audio")
    assert _historico() == {"sem audio": None}
    assert not pasta.exists()


def test_grava_wav_16k_mono(pasta):
    _liga()
    _dita("com audio", segundos=1)
    with wave.open(str(pasta / _historico()["com audio"])) as w:
        assert (w.getframerate(), w.getnchannels(), w.getsampwidth(), w.getnframes()) == (SR, 1, 2, SR)
        lido = np.frombuffer(w.readframes(SR), dtype="<i2") / 32767
    assert np.abs(lido - _tom(1)).max() < 1e-3


def test_audio_de_varios_blocos_sai_inteiro_e_sem_estourar(pasta, monkeypatch):
    monkeypatch.setattr(audio_store, "_CHUNK", 1000)
    _liga()
    audio_store.save(db.add("alto"), np.full(2500, 1.5, dtype=np.float32))
    with wave.open(str(pasta / _historico()["alto"])) as w:
        lido = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2")
    assert lido.size == 2500 and (lido == 32767).all()


def test_poda_apaga_os_mais_antigos_e_mantem_o_texto(pasta, monkeypatch):
    _liga(limite_mb=1)
    # relogio parado: ditados no mesmo segundo desempatam pelo id, inclusive do 9 para o 10
    monkeypatch.setattr(audio_store.time, "time", lambda: 1000)
    for i in range(1, 12):
        _dita(f"d{i}", segundos=10)  # ~312 KB: cabem 3 em 1 MB
    hist = _historico()
    assert len(hist) == 11
    assert [t for t, a in hist.items() if a] == ["d11", "d10", "d9"]
    assert audio_store.available() == {a for a in hist.values() if a}
    assert sum(f.stat().st_size for f in pasta.iterdir()) <= audio_store.MB


def test_audio_maior_que_o_limite_nao_apaga_os_outros():
    _liga(limite_mb=1)
    _dita("curto")
    _dita("enorme", segundos=40)
    hist = _historico()
    assert hist["curto"] in audio_store.available()
    assert hist["enorme"] is None


def test_limite_zero_nao_guarda_nada_e_apaga_o_que_havia(pasta):
    _liga()
    _dita("antes")
    _liga(limite_mb=0)
    _dita("depois")
    assert _historico() == {"antes": None, "depois": None}
    assert list(pasta.iterdir()) == []


@pytest.mark.parametrize("valor", [None, "abc", -1, float("inf")])
def test_limite_invalido_vira_o_padrao(valor):
    assert audio_store.limit_bytes({"audio_limit_mb": valor}) == 500 * audio_store.MB


def test_arquivo_ja_apagado_nao_atrapalha(pasta):
    _liga()
    _dita("um")
    _dita("dois")
    nome = _historico()["um"]
    (pasta / nome).unlink()
    assert nome not in audio_store.available()
    with pytest.raises(FileNotFoundError):
        audio_store.play(nome)
    audio_store.prune(0)
    assert _historico()["dois"] is None


def test_arquivo_que_some_ou_trava_durante_a_poda(pasta, monkeypatch):
    _liga()
    for t in ("some", "trava", "livre"):
        _dita(t)
    hist = _historico()
    (pasta / hist["some"]).unlink()
    original = audio_store.Path.unlink

    def unlink(self, *a, **k):
        if self.name == hist["trava"]:
            raise PermissionError("em uso")
        original(self, *a, **k)

    listagem = [(1, i, pasta / hist[t], 10) for i, t in enumerate(("some", "trava", "livre"))]
    monkeypatch.setattr(audio_store, "_files", lambda: listagem)
    monkeypatch.setattr(audio_store.Path, "unlink", unlink)
    audio_store.prune(10)
    # o travado fica para a proxima, e o mais novo nao paga por ele
    assert _historico() == {"some": None, "trava": hist["trava"], "livre": hist["livre"]}
    assert (pasta / hist["livre"]).exists()


def test_poda_nao_toca_em_arquivo_alheio(pasta):
    pasta.mkdir()
    (pasta / "minha-gravacao.wav").write_bytes(b"x" * 100)
    audio_store.prune(0)
    assert (pasta / "minha-gravacao.wav").exists()


def test_falha_ao_gravar_nao_propaga_nem_deixa_resto(pasta, monkeypatch):
    _liga()

    def disco_cheio(*_a):
        raise OSError("disco cheio")

    monkeypatch.setattr(audio_store.os, "replace", disco_cheio)
    _dita("texto fica")
    assert _historico() == {"texto fica": None}
    assert list(pasta.iterdir()) == []


@pytest.fixture
def app(monkeypatch):
    import ditar

    d = ditar.Ditador(model=None, language="pt", use_tray=False)
    d.colados = []
    d._transcribe = lambda _audio: "ola"
    d._inject = d.colados.append
    monkeypatch.setattr(ditar, "_foreground_app", lambda: "app")
    return d


def test_ditado_cola_e_fica_pronto_sem_esperar_o_arquivo(app, monkeypatch):
    _liga()
    liberar, colado_antes = threading.Event(), []
    gravar = audio_store._write

    def disco_lento(*a):
        colado_antes.append(list(app.colados))
        assert liberar.wait(5)
        gravar(*a)

    monkeypatch.setattr(audio_store, "_write", disco_lento)
    app._state = "transcribing"
    app._do_transcribe(_tom())
    assert (app.colados, app._state) == (["ola"], "idle")
    assert _historico() == {"ola": None}
    liberar.set()
    fim = time.time() + 5
    while _historico()["ola"] is None:
        assert time.time() < fim, "o audio nao foi gravado"
        time.sleep(0.01)
    assert colado_antes == [["ola"]]


def test_ditado_sobrevive_a_falha_do_audio(app, monkeypatch):
    def sem_thread(*_a, **_k):
        raise RuntimeError("can't start new thread")

    monkeypatch.setattr(audio_store.threading, "Thread", sem_thread)
    app._do_transcribe(_tom())
    assert (app.colados, app._state) == (["ola"], "idle")
    assert _historico() == {"ola": None}
