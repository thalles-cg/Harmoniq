import { useEffect, useState } from "react";
import { createFileRoute, Link, useNavigate } from "@tanstack/react-router";
import { Home, Music } from "lucide-react";

import { buscarUsuarioAutenticado } from "../services/auth";

import {
  aprovarSolicitacaoMusica,
  listarTodasSolicitacoesMusicas,
  rejeitarSolicitacaoMusica,
  type SolicitacaoMusicaResponse,
} from "../services/solicitacaoMusica";

import {
  aprovarSolicitacaoAcorde,
  listarTodasSolicitacoesAcordes,
  rejeitarSolicitacaoAcorde,
  type SolicitacaoAcordeResponse,
} from "../services/solicitacaoAcorde";

type StatusFiltro = "TODAS" | "PENDENTE" | "APROVADA" | "REJEITADA";
type Aba = "MUSICAS" | "ACORDES";

type DadosAprovacaoAcorde = {
  codigo: string;
  sufixo: string;
  nome: string;
  descricao: string;
  intervalos: string;
};

export const Route = createFileRoute("/admin")({
  component: AdminPage,
  head: () => ({
    meta: [{ title: "Administração | HarmoniQ" }],
  }),
});

function formatarData(data: string | null) {
  if (!data) return "Não avaliada";

  return new Date(data).toLocaleString("pt-BR");
}

function classeStatus(status: string) {
  switch (status) {
    case "PENDENTE":
      return "border-amber-500/30 bg-amber-500/10 text-amber-500";
    case "APROVADA":
      return "border-emerald-500/30 bg-emerald-500/10 text-emerald-500";
    case "REJEITADA":
      return "border-destructive/30 bg-destructive/10 text-destructive";
    default:
      return "border-border bg-muted text-muted-foreground";
  }
}

function AdminPage() {
  const navigate = useNavigate();

  const [carregando, setCarregando] = useState(true);
  const [processando, setProcessando] = useState(false);
  const [erro, setErro] = useState("");
  const [mensagem, setMensagem] = useState("");

  const [aba, setAba] = useState<Aba>("MUSICAS");
  const [filtro, setFiltro] = useState<StatusFiltro>("TODAS");

  const [musicas, setMusicas] = useState<SolicitacaoMusicaResponse[]>([]);
  const [acordes, setAcordes] = useState<SolicitacaoAcordeResponse[]>([]);

  const [rejeicaoMusicaId, setRejeicaoMusicaId] = useState<number | null>(null);
  const [motivoMusica, setMotivoMusica] = useState("");

  const [rejeicaoAcordeId, setRejeicaoAcordeId] = useState<number | null>(null);
  const [motivoAcorde, setMotivoAcorde] = useState("");

  const [aprovacaoAcordeId, setAprovacaoAcordeId] = useState<number | null>(null);
  const [dadosAprovacao, setDadosAprovacao] = useState<DadosAprovacaoAcorde>({
    codigo: "",
    sufixo: "",
    nome: "",
    descricao: "",
    intervalos: "",
  });

  async function carregarSolicitacoes() {
    const [listaMusicas, listaAcordes] = await Promise.all([
      listarTodasSolicitacoesMusicas(),
      listarTodasSolicitacoesAcordes(),
    ]);

    setMusicas(listaMusicas);
    setAcordes(listaAcordes);
  }

  useEffect(() => {
    async function verificarAcesso() {
      try {
        const usuario = await buscarUsuarioAutenticado();

        if (!usuario) {
          await navigate({ to: "/login" });
          return;
        }

        if (usuario.papel !== "ADMIN") {
          await navigate({ to: "/" });
          return;
        }

        await carregarSolicitacoes();
      } catch (error) {
        setErro(
          error instanceof Error
            ? error.message
            : "Não foi possível carregar as solicitações."
        );
      } finally {
        setCarregando(false);
      }
    }

    verificarAcesso();
  }, [navigate]);

  function limparMensagens() {
    setErro("");
    setMensagem("");
  }

  async function atualizarListas() {
    await carregarSolicitacoes();
  }

  async function handleAprovarMusica(id: number) {
    if (!window.confirm("Deseja realmente aprovar esta música?")) return;

    limparMensagens();
    setProcessando(true);

    try {
      await aprovarSolicitacaoMusica(id);
      await atualizarListas();
      setMensagem("Solicitação de música aprovada com sucesso.");
    } catch (error) {
      setErro(
        error instanceof Error ? error.message : "Erro ao aprovar a música."
      );
    } finally {
      setProcessando(false);
    }
  }

  async function handleRejeitarMusica(id: number) {
    if (!motivoMusica.trim()) {
      setErro("Informe o motivo da rejeição da música.");
      return;
    }

    limparMensagens();
    setProcessando(true);

    try {
      await rejeitarSolicitacaoMusica(id, motivoMusica.trim());
      await atualizarListas();

      setRejeicaoMusicaId(null);
      setMotivoMusica("");
      setMensagem("Solicitação de música rejeitada com sucesso.");
    } catch (error) {
      setErro(
        error instanceof Error ? error.message : "Erro ao rejeitar a música."
      );
    } finally {
      setProcessando(false);
    }
  }

  async function handleAprovarAcorde(id: number) {
    const intervalos = dadosAprovacao.intervalos
      .split(",")
      .map((valor) => valor.trim())
      .filter((valor) => valor !== "")
      .map(Number);

    if (
      !dadosAprovacao.codigo.trim() ||
      !dadosAprovacao.sufixo.trim() ||
      !dadosAprovacao.nome.trim() ||
      !dadosAprovacao.descricao.trim() ||
      intervalos.length < 2 ||
      intervalos.some((valor) => !Number.isInteger(valor))
    ) {
      setErro(
        "Preencha todos os campos da aprovação e informe intervalos válidos."
      );
      return;
    }

    limparMensagens();
    setProcessando(true);

    try {
      await aprovarSolicitacaoAcorde(id, {
        codigo: dadosAprovacao.codigo.trim(),
        sufixo: dadosAprovacao.sufixo.trim(),
        nome: dadosAprovacao.nome.trim(),
        descricao: dadosAprovacao.descricao.trim(),
        intervalos,
      });

      await atualizarListas();

      setAprovacaoAcordeId(null);
      setDadosAprovacao({
        codigo: "",
        sufixo: "",
        nome: "",
        descricao: "",
        intervalos: "",
      });

      setMensagem("Acorde aprovado e adicionado ao catálogo com sucesso.");
    } catch (error) {
      setErro(
        error instanceof Error ? error.message : "Erro ao aprovar o acorde."
      );
    } finally {
      setProcessando(false);
    }
  }

  async function handleRejeitarAcorde(id: number) {
    if (!motivoAcorde.trim()) {
      setErro("Informe o motivo da rejeição do acorde.");
      return;
    }

    limparMensagens();
    setProcessando(true);

    try {
      await rejeitarSolicitacaoAcorde(id, motivoAcorde.trim());
      await atualizarListas();

      setRejeicaoAcordeId(null);
      setMotivoAcorde("");
      setMensagem("Solicitação de acorde rejeitada com sucesso.");
    } catch (error) {
      setErro(
        error instanceof Error ? error.message : "Erro ao rejeitar o acorde."
      );
    } finally {
      setProcessando(false);
    }
  }

  const musicasFiltradas = musicas.filter(
    (solicitacao) =>
      filtro === "TODAS" || solicitacao.status === filtro
  );

  const acordesFiltrados = acordes.filter(
    (solicitacao) =>
      filtro === "TODAS" || solicitacao.status === filtro
  );

  if (carregando) {
    return (
      <main className="min-h-screen bg-background px-6 py-16 text-center text-muted-foreground">
        Carregando painel administrativo...
      </main>
    );
  }

  return (
    <main className="min-h-screen bg-background px-4 py-10 text-foreground sm:px-6">
      {/* Barra superior */}
      <header className="pointer-events-none absolute inset-x-0 top-0 z-10 flex items-center justify-between px-5 py-5">
        <div className="pointer-events-auto flex items-center gap-2 rounded-full bg-background/50 px-4 py-2 backdrop-blur-md">
          <Music className="size-4 text-emerald" />
          <span className="font-display text-sm font-semibold tracking-tight">
            HarmoniQ
          </span>
        </div>

        <Link
          to="/"
          className="pointer-events-auto flex items-center gap-2 rounded-full bg-background/50 px-4 py-2 text-sm font-medium backdrop-blur-md transition-colors hover:bg-background/70"
        >
          <Home className="size-4 text-emerald" />
          <span>Início</span>
        </Link>
      </header>

      <div className="mx-auto max-w-5xl pt-16">
        <div className="mb-8">
          <p className="mb-2 text-sm font-medium uppercase tracking-widest text-primary">
            HarmoniQ
          </p>

          <h1 className="font-display text-3xl font-bold">
            Painel administrativo
          </h1>

          <p className="mt-2 text-muted-foreground">
            Gerencie as contribuições enviadas pelos usuários.
          </p>
        </div>

        {erro && (
          <div className="mb-5 rounded-xl border border-destructive/30 bg-destructive/10 p-4 text-sm text-destructive">
            {erro}
          </div>
        )}

        {mensagem && (
          <div className="mb-5 rounded-xl border border-emerald-500/30 bg-emerald-500/10 p-4 text-sm text-emerald-500">
            {mensagem}
          </div>
        )}

        {/* Abas */}
        <div className="mb-6 flex flex-wrap gap-2 border-b border-border">
          <button
            type="button"
            onClick={() => {
              setAba("MUSICAS");
              limparMensagens();
            }}
            className={`border-b-2 px-4 py-3 text-sm font-medium transition ${
              aba === "MUSICAS"
                ? "border-primary text-primary"
                : "border-transparent text-muted-foreground hover:text-foreground"
            }`}
          >
            Solicitações de músicas ({musicas.length})
          </button>

          <button
            type="button"
            onClick={() => {
              setAba("ACORDES");
              limparMensagens();
            }}
            className={`border-b-2 px-4 py-3 text-sm font-medium transition ${
              aba === "ACORDES"
                ? "border-primary text-primary"
                : "border-transparent text-muted-foreground hover:text-foreground"
            }`}
          >
            Solicitações de acordes ({acordes.length})
          </button>
        </div>

        {/* Filtros */}
        <div className="mb-6 flex flex-wrap items-center gap-2">
          <span className="mr-2 text-sm text-muted-foreground">
            Filtrar por status:
          </span>

          {(["TODAS", "PENDENTE", "APROVADA", "REJEITADA"] as StatusFiltro[]).map(
            (status) => (
              <button
                key={status}
                type="button"
                onClick={() => setFiltro(status)}
                className={`rounded-full border px-3 py-1.5 text-xs font-medium transition ${
                  filtro === status
                    ? "border-primary bg-primary text-primary-foreground"
                    : "border-border text-muted-foreground hover:bg-muted"
                }`}
              >
                {status === "TODAS" ? "Todas" : status}
              </button>
            )
          )}
        </div>

        {/* Solicitações de músicas */}
        {aba === "MUSICAS" && (
          <section className="space-y-5">
            {musicasFiltradas.length === 0 && (
              <p className="rounded-2xl border border-border p-8 text-center text-muted-foreground">
                Nenhuma solicitação de música encontrada.
              </p>
            )}

            {musicasFiltradas.map((solicitacao) => (
              <article
                key={solicitacao.id}
                className="rounded-2xl border border-border bg-card p-5 shadow-sm"
              >
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <h2 className="text-xl font-semibold">
                      {solicitacao.titulo}
                    </h2>
                    <p className="text-sm text-muted-foreground">
                      {solicitacao.artista_nome}
                    </p>
                  </div>

                  <span
                    className={`rounded-full border px-3 py-1 text-xs font-semibold ${classeStatus(
                      solicitacao.status
                    )}`}
                  >
                    {solicitacao.status}
                  </span>
                </div>

                <div className="mt-5 grid gap-3 text-sm sm:grid-cols-2">
                  <p>
                    <span className="text-muted-foreground">Solicitante: </span>
                    {solicitacao.usuario?.nome ?? "Não informado"}
                  </p>

                  <p>
                    <span className="text-muted-foreground">E-mail: </span>
                    {solicitacao.usuario?.email ?? "Não informado"}
                  </p>

                  <p>
                    <span className="text-muted-foreground">Tom: </span>
                    {solicitacao.tom || "Não informado"}
                  </p>

                  <p>
                    <span className="text-muted-foreground">Enviada em: </span>
                    {formatarData(solicitacao.data_envio)}
                  </p>

                  <p>
                    <span className="text-muted-foreground">Avaliada em: </span>
                    {formatarData(solicitacao.data_avaliacao)}
                  </p>
                </div>

                <div className="mt-5">
                  <h3 className="mb-2 text-sm font-semibold">Acordes</h3>
                  <div className="flex flex-wrap gap-2">
                    {[...solicitacao.acordes]
                      .sort((a, b) => a.posicao - b.posicao)
                      .map((item, index) => (
                        <span
                          key={`${item.acorde_id}-${index}`}
                          className="rounded-lg bg-muted px-3 py-1.5 text-sm"
                        >
                          {item.acorde?.nome_cifra ?? "?"}
                        </span>
                      ))}
                  </div>
                </div>

                <div className="mt-5">
                  <h3 className="mb-2 text-sm font-semibold">Letra</h3>
                  <pre className="max-h-72 overflow-auto whitespace-pre-wrap rounded-xl bg-muted/50 p-4 font-sans text-sm leading-relaxed">
                    {solicitacao.letra}
                  </pre>
                </div>

                {solicitacao.motivo_rejeicao && (
                  <div className="mt-4 rounded-xl border border-destructive/20 bg-destructive/5 p-3 text-sm">
                    <strong className="text-destructive">
                      Motivo da rejeição:
                    </strong>
                    <p className="mt-1">{solicitacao.motivo_rejeicao}</p>
                  </div>
                )}

                {solicitacao.status === "PENDENTE" && (
                  <div className="mt-5 border-t border-border pt-4">
                    {rejeicaoMusicaId === solicitacao.id ? (
                      <div className="space-y-3">
                        <label className="block text-sm font-medium">
                          Motivo da rejeição
                        </label>

                        <textarea
                          value={motivoMusica}
                          onChange={(event) =>
                            setMotivoMusica(event.target.value)
                          }
                          rows={3}
                          maxLength={1000}
                          placeholder="Descreva por que a solicitação será rejeitada..."
                          className="w-full rounded-xl border border-border bg-background p-3 text-sm outline-none focus:border-primary"
                        />

                        <div className="flex flex-wrap gap-2">
                          <button
                            type="button"
                            disabled={processando}
                            onClick={() =>
                              handleRejeitarMusica(solicitacao.id)
                            }
                            className="rounded-xl bg-destructive px-4 py-2 text-sm font-medium text-white disabled:opacity-50"
                          >
                            Confirmar rejeição
                          </button>

                          <button
                            type="button"
                            onClick={() => {
                              setRejeicaoMusicaId(null);
                              setMotivoMusica("");
                            }}
                            className="rounded-xl border border-border px-4 py-2 text-sm"
                          >
                            Cancelar
                          </button>
                        </div>
                      </div>
                    ) : (
                      <div className="flex flex-wrap gap-2">
                        <button
                          type="button"
                          disabled={processando}
                          onClick={() =>
                            handleAprovarMusica(solicitacao.id)
                          }
                          className="rounded-xl bg-emerald-600 px-4 py-2 text-sm font-medium text-white disabled:opacity-50"
                        >
                          Aprovar música
                        </button>

                        <button
                          type="button"
                          disabled={processando}
                          onClick={() => {
                            limparMensagens();
                            setRejeicaoMusicaId(solicitacao.id);
                            setMotivoMusica("");
                          }}
                          className="rounded-xl border border-destructive/40 px-4 py-2 text-sm font-medium text-destructive disabled:opacity-50"
                        >
                          Rejeitar música
                        </button>
                      </div>
                    )}
                  </div>
                )}
              </article>
            ))}
          </section>
        )}

        {/* Solicitações de acordes */}
        {aba === "ACORDES" && (
          <section className="space-y-5">
            {acordesFiltrados.length === 0 && (
              <p className="rounded-2xl border border-border p-8 text-center text-muted-foreground">
                Nenhuma solicitação de acorde encontrada.
              </p>
            )}

            {acordesFiltrados.map((solicitacao) => (
              <article
                key={solicitacao.id}
                className="rounded-2xl border border-border bg-card p-5 shadow-sm"
              >
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <h2 className="text-xl font-semibold">
                      {solicitacao.nome_cifra}
                    </h2>
                    <p className="mt-1 text-sm text-muted-foreground">
                      Solicitação de novo acorde
                    </p>
                  </div>

                  <span
                    className={`rounded-full border px-3 py-1 text-xs font-semibold ${classeStatus(
                      solicitacao.status
                    )}`}
                  >
                    {solicitacao.status}
                  </span>
                </div>

                <div className="mt-5 grid gap-3 text-sm sm:grid-cols-2">
                  <p>
                    <span className="text-muted-foreground">Solicitante: </span>
                    {solicitacao.usuario?.nome ?? "Não informado"}
                  </p>

                  <p>
                    <span className="text-muted-foreground">E-mail: </span>
                    {solicitacao.usuario?.email ?? "Não informado"}
                  </p>

                  <p>
                    <span className="text-muted-foreground">Enviada em: </span>
                    {formatarData(solicitacao.data_envio)}
                  </p>

                  <p>
                    <span className="text-muted-foreground">Avaliada em: </span>
                    {formatarData(solicitacao.data_avaliacao)}
                  </p>
                </div>

                {solicitacao.motivo_rejeicao && (
                  <div className="mt-4 rounded-xl border border-destructive/20 bg-destructive/5 p-3 text-sm">
                    <strong className="text-destructive">
                      Motivo da rejeição:
                    </strong>
                    <p className="mt-1">{solicitacao.motivo_rejeicao}</p>
                  </div>
                )}

                {solicitacao.status === "PENDENTE" && (
                  <div className="mt-5 border-t border-border pt-4">
                    {aprovacaoAcordeId === solicitacao.id ? (
                      <div className="space-y-4">
                        <h3 className="font-semibold">
                          Dados da qualidade do acorde
                        </h3>

                        <p className="text-sm text-muted-foreground">
                          Informe os dados que serão usados para cadastrar a
                          qualidade e gerar suas variações para as 12 notas.
                          O sufixo deve corresponder ao sufixo interpretado
                          pelo backend para a cifra solicitada.
                        </p>

                        <div className="grid gap-3 sm:grid-cols-2">
                          <div>
                            <label className="mb-1 block text-sm font-medium">
                              Código
                            </label>
                            <input
                              value={dadosAprovacao.codigo}
                              onChange={(event) =>
                                setDadosAprovacao({
                                  ...dadosAprovacao,
                                  codigo: event.target.value,
                                })
                              }
                              placeholder="Ex.: add9"
                              className="w-full rounded-xl border border-border bg-background p-3 text-sm outline-none focus:border-primary"
                            />
                          </div>

                          <div>
                            <label className="mb-1 block text-sm font-medium">
                              Sufixo
                            </label>
                            <input
                              value={dadosAprovacao.sufixo}
                              onChange={(event) =>
                                setDadosAprovacao({
                                  ...dadosAprovacao,
                                  sufixo: event.target.value,
                                })
                              }
                              placeholder="Ex.: add9"
                              className="w-full rounded-xl border border-border bg-background p-3 text-sm outline-none focus:border-primary"
                            />
                          </div>

                          <div>
                            <label className="mb-1 block text-sm font-medium">
                              Nome
                            </label>
                            <input
                              value={dadosAprovacao.nome}
                              onChange={(event) =>
                                setDadosAprovacao({
                                  ...dadosAprovacao,
                                  nome: event.target.value,
                                })
                              }
                              placeholder="Ex.: Acorde maior com nona adicionada"
                              className="w-full rounded-xl border border-border bg-background p-3 text-sm outline-none focus:border-primary"
                            />
                          </div>

                          <div>
                            <label className="mb-1 block text-sm font-medium">
                              Intervalos
                            </label>
                            <input
                              value={dadosAprovacao.intervalos}
                              onChange={(event) =>
                                setDadosAprovacao({
                                  ...dadosAprovacao,
                                  intervalos: event.target.value,
                                })
                              }
                              placeholder="Ex.: 0, 4, 7, 14"
                              className="w-full rounded-xl border border-border bg-background p-3 text-sm outline-none focus:border-primary"
                            />
                            <p className="mt-1 text-xs text-muted-foreground">
                              Separe os intervalos por vírgula.
                            </p>
                          </div>
                        </div>

                        <div>
                          <label className="mb-1 block text-sm font-medium">
                            Descrição
                          </label>
                          <textarea
                            value={dadosAprovacao.descricao}
                            onChange={(event) =>
                              setDadosAprovacao({
                                ...dadosAprovacao,
                                descricao: event.target.value,
                              })
                            }
                            rows={3}
                            placeholder="Descreva a composição ou característica do acorde..."
                            className="w-full rounded-xl border border-border bg-background p-3 text-sm outline-none focus:border-primary"
                          />
                        </div>

                        <div className="flex flex-wrap gap-2">
                          <button
                            type="button"
                            disabled={processando}
                            onClick={() =>
                              handleAprovarAcorde(solicitacao.id)
                            }
                            className="rounded-xl bg-emerald-600 px-4 py-2 text-sm font-medium text-white disabled:opacity-50"
                          >
                            Confirmar aprovação
                          </button>

                          <button
                            type="button"
                            onClick={() => setAprovacaoAcordeId(null)}
                            className="rounded-xl border border-border px-4 py-2 text-sm"
                          >
                            Cancelar
                          </button>
                        </div>
                      </div>
                    ) : rejeicaoAcordeId === solicitacao.id ? (
                      <div className="space-y-3">
                        <label className="block text-sm font-medium">
                          Motivo da rejeição
                        </label>

                        <textarea
                          value={motivoAcorde}
                          onChange={(event) =>
                            setMotivoAcorde(event.target.value)
                          }
                          rows={3}
                          maxLength={1000}
                          placeholder="Descreva por que a solicitação será rejeitada..."
                          className="w-full rounded-xl border border-border bg-background p-3 text-sm outline-none focus:border-primary"
                        />

                        <div className="flex flex-wrap gap-2">
                          <button
                            type="button"
                            disabled={processando}
                            onClick={() =>
                              handleRejeitarAcorde(solicitacao.id)
                            }
                            className="rounded-xl bg-destructive px-4 py-2 text-sm font-medium text-white disabled:opacity-50"
                          >
                            Confirmar rejeição
                          </button>

                          <button
                            type="button"
                            onClick={() => {
                              setRejeicaoAcordeId(null);
                              setMotivoAcorde("");
                            }}
                            className="rounded-xl border border-border px-4 py-2 text-sm"
                          >
                            Cancelar
                          </button>
                        </div>
                      </div>
                    ) : (
                      <div className="flex flex-wrap gap-2">
                        <button
                          type="button"
                          disabled={processando}
                          onClick={() => {
                            limparMensagens();
                            setRejeicaoAcordeId(null);
                            setAprovacaoAcordeId(solicitacao.id);
                            setDadosAprovacao({
                              codigo: "",
                              sufixo: "",
                              nome: "",
                              descricao: "",
                              intervalos: "",
                            });
                          }}
                          className="rounded-xl bg-emerald-600 px-4 py-2 text-sm font-medium text-white disabled:opacity-50"
                        >
                          Aprovar acorde
                        </button>

                        <button
                          type="button"
                          disabled={processando}
                          onClick={() => {
                            limparMensagens();
                            setAprovacaoAcordeId(null);
                            setRejeicaoAcordeId(solicitacao.id);
                            setMotivoAcorde("");
                          }}
                          className="rounded-xl border border-destructive/40 px-4 py-2 text-sm font-medium text-destructive disabled:opacity-50"
                        >
                          Rejeitar acorde
                        </button>
                      </div>
                    )}
                  </div>
                )}
              </article>
            ))}
          </section>
        )}
      </div>
    </main>
  );
}
