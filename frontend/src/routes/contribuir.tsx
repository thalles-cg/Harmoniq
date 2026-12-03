import { FormEvent, useEffect, useState } from "react";
import { createFileRoute, Link, useNavigate } from "@tanstack/react-router";
import {
  ArrowLeft,
  Check,
  LoaderCircle,
  Music,
  Send,
} from "lucide-react";

import { buscarUsuarioAutenticado } from "@/services/auth";
import { buscarAcordes, type Acorde } from "@/services/acorde";
import { buscarNotas, type Nota } from "@/services/nota";
import {
  criarSolicitacaoMusica,
  type SolicitacaoMusicaResponse,
} from "@/services/solicitacaoMusica";
import {
  criarSolicitacaoAcorde,
  listarMinhasSolicitacoesAcordes,
} from "@/services/solicitacaoAcorde";

export const Route = createFileRoute("/contribuir")({
  head: () => ({
    meta: [
      { title: "Contribuir com música — HarmoniQ" },
      {
        name: "description",
        content: "Envie uma música para contribuir com o catálogo do HarmoniQ.",
      },
    ],
  }),
  component: Contribuir,
});

function normalizarCifra(cifra: string) {
  return cifra
    .replace(/[\u200B-\u200D\uFEFF]/g, "")
    .trim()
    .toLowerCase();
}

function ehMarcacaoDeSecao(texto: string) {
  const normalizado = normalizarCifra(texto);

  return /^(intro|introdução|introducao|verso|refrão|refrao|pré-refrão|pre-refrão|pre-refrao|ponte|solo|final|instrumental|abertura|primeira parte|segunda parte|terceira parte|refrão \d+|refrao \d+|parte [a-z0-9]+)$/i.test(
    normalizado
  );
}

function pareceCifra(texto: string) {
  const conteudo = texto.trim();

  if (!conteudo || ehMarcacaoDeSecao(conteudo)) {
    return false;
  }

  const partes = conteudo.split("/");

  if (partes.length > 2) {
    return false;
  }

  const acorde = partes[0]?.trim() ?? "";

  return /^[A-Ga-g](?:#|b)?[A-Za-z0-9()+\-#b°ºøΔ]*$/.test(
    acorde
  );
}

function interpretarCifra(cifra: string) {
  const partes = cifra
    .replace(/[\u200B-\u200D\uFEFF]/g, "")
    .trim()
    .split("/");

  if (partes.length > 2) {
    return {
      acorde: "",
      baixo: null,
      baixoInvalido: true,
    };
  }

  const acorde = partes[0]?.trim() ?? "";

  if (partes.length === 1) {
    return {
      acorde,
      baixo: null,
      baixoInvalido: false,
    };
  }

  const baixo = partes[1]?.trim() ?? "";
  const baixoValido = /^[A-Ga-g](?:#|b)?$/.test(baixo);

  return {
    acorde,
    baixo: baixoValido ? baixo : null,
    baixoInvalido: !baixoValido,
  };
}

function Contribuir() {
  const navigate = useNavigate();

  const [titulo, setTitulo] = useState("");
  const [artista, setArtista] = useState("");
  const [tom, setTom] = useState("");
  const [letra, setLetra] = useState("");

  const [acordes, setAcordes] = useState<Acorde[]>([]);
  const [notas, setNotas] = useState<Nota[]>([]);
  const [acordesSolicitados, setAcordesSolicitados] = useState<Set<string>>(
    new Set()
  );

  const [carregando, setCarregando] = useState(true);
  const [enviando, setEnviando] = useState(false);
  const [solicitandoAcorde, setSolicitandoAcorde] = useState("");
  const [erro, setErro] = useState("");

  const [solicitacaoCriada, setSolicitacaoCriada] =
    useState<SolicitacaoMusicaResponse | null>(null);

  useEffect(() => {
    let ativo = true;

    async function inicializar() {
      try {
        const usuario = await buscarUsuarioAutenticado();

        if (!usuario) {
          await navigate({ to: "/login" });
          return;
        }

        const [catalogo, catalogoNotas, solicitacoes] = await Promise.all([
          buscarAcordes(),
          buscarNotas(),
          listarMinhasSolicitacoesAcordes(),
        ]);

        if (ativo) {
          setAcordes(catalogo);
          setNotas(catalogoNotas);

          const pendentes = new Set(
            solicitacoes
              .filter((solicitacao) => solicitacao.status === "PENDENTE")
              .map((solicitacao) =>
                normalizarCifra(solicitacao.nome_cifra)
              )
          );

          setAcordesSolicitados(pendentes);
        }
      } catch (error) {
        if (ativo) {
          setErro(
            error instanceof Error
              ? error.message
              : "Não foi possível carregar os dados."
          );
        }
      } finally {
        if (ativo) {
          setCarregando(false);
        }
      }
    }

    inicializar();

    return () => {
      ativo = false;
    };
  }, [navigate]);

  // Extrai somente os conteúdos entre colchetes que possuem formato de cifra.
  // Marcações como [Refrão] e [Primeira Parte] são ignoradas.
  const cifrasNaLetra = Array.from(
    letra.matchAll(/\[([^\]]+)\]/g),
    (match) => match[1]?.trim() ?? ""
  ).filter(pareceCifra);

  // Lista sem repetição apenas para exibir os estados na interface.
  const cifrasUnicas = [
    ...new Set(
      cifrasNaLetra.map((cifra) =>
        cifra.replace(/[\u200B-\u200D\uFEFF]/g, "").trim()
      )
    ),
  ];

  const acordesPorNome = new Map(
    acordes.map((acorde) => [
      normalizarCifra(acorde.nome_cifra),
      acorde,
    ])
  );

  const notasPorNome = new Map(
    notas.map((nota) => [
      normalizarCifra(nota.nome),
      nota,
    ])
  );

  // Verifica os acordes principais, sem considerar o baixo.
  const acordesDesconhecidos = [
    ...new Set(
      cifrasUnicas
        .map(interpretarCifra)
        .filter(
          (item) =>
            item.acorde &&
            !acordesPorNome.has(normalizarCifra(item.acorde))
        )
        .map((item) => item.acorde)
    ),
  ];

  // Identifica baixos com formato inválido.
  const baixosInvalidos = cifrasUnicas.filter(
    (cifra) => interpretarCifra(cifra).baixoInvalido
  );

  // Identifica notas válidas na escrita, mas ausentes do catálogo.
  const baixosDesconhecidos = cifrasUnicas.filter((cifra) => {
    const interpretada = interpretarCifra(cifra);

    return (
      !interpretada.baixoInvalido &&
      interpretada.baixo !== null &&
      !notasPorNome.has(normalizarCifra(interpretada.baixo))
    );
  });

  // A sequência é derivada diretamente das cifras da letra.
  // Repetições são preservadas.
  const acordesOcorrencias = cifrasNaLetra.map((cifra) => {
    const interpretada = interpretarCifra(cifra);

    const acorde = acordesPorNome.get(
      normalizarCifra(interpretada.acorde)
    );

    const notaBaixo =
      interpretada.baixo !== null
        ? notasPorNome.get(normalizarCifra(interpretada.baixo))
        : undefined;

    return {
      acorde_id: acorde?.id,
      nota_baixo_id: notaBaixo?.id ?? null,
    };
  });

  async function handleSolicitarAcorde(cifra: string) {
    setErro("");
    setSolicitandoAcorde(cifra);

    try {
      await criarSolicitacaoAcorde({
        nome_cifra: cifra,
      });

      setAcordesSolicitados((atuais) => {
        const novos = new Set(atuais);
        novos.add(normalizarCifra(cifra));
        return novos;
      });
    } catch (error) {
      setErro(
        error instanceof Error
          ? error.message
          : "Não foi possível solicitar a inclusão do acorde."
      );
    } finally {
      setSolicitandoAcorde("");
    }
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setErro("");

    if (cifrasNaLetra.length === 0) {
      setErro(
        "Nenhuma cifra foi identificada. Insira os acordes entre colchetes, por exemplo: [C], [Am], [F] e [G]."
      );
      return;
    }

    if (baixosInvalidos.length > 0) {
      setErro(
        `Existem baixos com formato inválido: ${baixosInvalidos.join(", ")}. Informe apenas uma nota após a barra, como [Em/C].`
      );
      return;
    }

    if (baixosDesconhecidos.length > 0) {
      setErro(
        `As seguintes notas de baixo não foram encontradas no catálogo: ${baixosDesconhecidos.join(", ")}.`
      );
      return;
    }

    if (acordesDesconhecidos.length > 0) {
      setErro(
        "Existem acordes que ainda não estão disponíveis no catálogo. Solicite a inclusão e aguarde a aprovação."
      );
      return;
    }

    if (
      acordesOcorrencias.some(
        (item) => item.acorde_id === undefined
      )
    ) {
      setErro(
        "Não foi possível identificar todos os acordes da letra. Verifique as cifras informadas."
      );
      return;
    }

    setEnviando(true);

    try {
      const resultado = await criarSolicitacaoMusica({
        titulo: titulo.trim(),
        artista_nome: artista.trim(),
        letra: letra.trim(),
        tom: tom.trim() || null,
        acordes: acordesOcorrencias.map((item) => ({
          acorde_id: item.acorde_id!,
          nota_baixo_id: item.nota_baixo_id,
        })),
      });

      setSolicitacaoCriada(resultado);
    } catch (error) {
      setErro(
        error instanceof Error
          ? error.message
          : "Não foi possível enviar sua contribuição."
      );
    } finally {
      setEnviando(false);
    }
  }

  if (carregando) {
    return (
      <main className="grid min-h-dvh place-items-center bg-background font-sans text-foreground">
        <div className="flex items-center gap-2 text-sm text-muted-foreground">
          <LoaderCircle className="size-5 animate-spin" />
          Carregando...
        </div>
      </main>
    );
  }

  return (
    <main className="min-h-dvh bg-background font-sans text-foreground">
      <div className="mx-auto flex w-full max-w-3xl flex-col px-4 py-6 pb-16 sm:px-6">
        <header className="mb-10 flex items-center justify-between">
          <Link
            to="/"
            className="flex items-center gap-2 rounded-full border border-border bg-background/50 px-4 py-2 text-sm font-medium backdrop-blur-md transition-colors hover:bg-background/70"
          >
            <ArrowLeft className="size-4" />
            Voltar
          </Link>

          <div className="flex items-center gap-2 rounded-full border border-border bg-background/50 px-4 py-2">
            <Music className="size-4 text-emerald" />
            <span className="font-display text-sm font-semibold">
              HarmoniQ
            </span>
          </div>
        </header>

        <div className="mb-8">
          <h1 className="font-display text-3xl font-bold">
            Contribuir com música
          </h1>

          <p className="mt-2 text-sm text-muted-foreground">
            Adicione uma música ao nosso catálogo colaborativo.
          </p>
        </div>

        {solicitacaoCriada ? (
          <section className="glass space-y-5 rounded-2xl p-6">
            <div className="flex items-center gap-3">
              <span className="grid size-11 place-items-center rounded-full bg-emerald/10 text-emerald">
                <Check className="size-6" />
              </span>

              <div>
                <h2 className="font-display text-lg font-semibold">
                  Contribuição enviada!
                </h2>

                <p className="text-sm text-muted-foreground">
                  Sua solicitação foi registrada com sucesso.
                </p>
              </div>
            </div>

            <div className="rounded-xl border border-border bg-background/40 p-4">
              <p className="font-medium">{solicitacaoCriada.titulo}</p>

              <p className="mt-1 text-sm text-muted-foreground">
                {solicitacaoCriada.artista_nome}
              </p>

              <p className="mt-3 text-xs text-muted-foreground">
                Código da solicitação: #{solicitacaoCriada.id}
              </p>

              <p className="mt-2 text-sm font-medium text-emerald">
                Status: Pendente de avaliação
              </p>
            </div>

            <p className="text-sm text-muted-foreground">
              A música ainda não faz parte do catálogo oficial. Ela ficará
              disponível nas buscas após ser aprovada.
            </p>

            <Link
              to="/"
              className="flex w-full items-center justify-center gap-2 rounded-xl bg-primary px-4 py-3 text-sm font-semibold text-primary-foreground transition-opacity hover:opacity-90"
            >
              Voltar ao HarmoniQ
            </Link>
          </section>
        ) : (
          <form onSubmit={handleSubmit} className="space-y-6">
            <section className="glass space-y-5 rounded-2xl p-5">
              <h2 className="font-display text-lg font-semibold">
                Informações da música
              </h2>

              <div>
                <label
                  htmlFor="titulo"
                  className="mb-2 block text-sm font-medium"
                >
                  Título
                </label>

                <input
                  id="titulo"
                  value={titulo}
                  onChange={(event) => setTitulo(event.target.value)}
                  maxLength={255}
                  required
                  placeholder="Nome da música"
                  className="w-full rounded-xl border border-border bg-background/50 px-4 py-3 text-sm outline-none transition focus:ring-2 focus:ring-ring"
                />
              </div>

              <div>
                <label
                  htmlFor="artista"
                  className="mb-2 block text-sm font-medium"
                >
                  Artista
                </label>

                <input
                  id="artista"
                  value={artista}
                  onChange={(event) => setArtista(event.target.value)}
                  maxLength={255}
                  required
                  placeholder="Nome do artista"
                  className="w-full rounded-xl border border-border bg-background/50 px-4 py-3 text-sm outline-none transition focus:ring-2 focus:ring-ring"
                />
              </div>

              <div>
                <label
                  htmlFor="tom"
                  className="mb-2 block text-sm font-medium"
                >
                  Tom <span className="text-muted-foreground">(opcional)</span>
                </label>

                <input
                  id="tom"
                  value={tom}
                  onChange={(event) => setTom(event.target.value)}
                  maxLength={3}
                  placeholder="Ex.: C, Am, F#"
                  className="w-full rounded-xl border border-border bg-background/50 px-4 py-3 text-sm outline-none transition focus:ring-2 focus:ring-ring"
                />
              </div>

              <div>
                <label
                  htmlFor="letra"
                  className="mb-2 block text-sm font-medium"
                >
                  Letra e cifra
                </label>

                <textarea
                  id="letra"
                  value={letra}
                  onChange={(event) => {
                    setLetra(event.target.value);
                    setErro("");
                  }}
                  required
                  rows={10}
                  placeholder={
                    "Digite a letra e coloque as cifras entre colchetes.\n\n[C] Primeira frase\n[Am] Segunda frase\n[F] Terceira frase\n[G] Quarta frase\n\nExemplo com baixo: [Em/C]"
                  }
                  className="w-full resize-y rounded-xl border border-border bg-background/50 px-4 py-3 text-sm leading-relaxed outline-none transition focus:ring-2 focus:ring-ring"
                />

                <div className="mt-3 space-y-3 rounded-xl border border-border bg-background/30 p-4">
                  <p className="text-sm font-medium">
                    Verificação dos acordes
                  </p>

                  {cifrasUnicas.length === 0 ? (
                    <p className="text-sm text-muted-foreground">
                      Insira as cifras entre colchetes na letra para que o
                      sistema possa identificá-las automaticamente.
                    </p>
                  ) : (
                    <div className="space-y-2">
                      {cifrasUnicas.map((cifra) => {
                        const interpretada = interpretarCifra(cifra);

                        const disponivel = acordesPorNome.has(
                          normalizarCifra(interpretada.acorde)
                        );

                        const baixoDisponivel =
                          interpretada.baixo === null ||
                          notasPorNome.has(
                            normalizarCifra(interpretada.baixo)
                          );

                        const solicitada = acordesSolicitados.has(
                          normalizarCifra(interpretada.acorde)
                        );

                        return (
                          <div
                            key={normalizarCifra(cifra)}
                            className="flex items-center justify-between gap-3"
                          >
                            <span className="text-sm font-semibold">
                              {cifra}
                            </span>

                            {interpretada.baixoInvalido ? (
                              <span className="text-xs font-medium text-destructive">
                                Baixo inválido
                              </span>
                            ) : disponivel && baixoDisponivel ? (
                              <span className="flex items-center gap-1.5 text-xs font-medium text-emerald">
                                <Check className="size-3.5" />
                                Acorde disponível
                              </span>
                            ) : disponivel && !baixoDisponivel ? (
                              <span className="text-xs font-medium text-amber-600">
                                Nota de baixo não encontrada
                              </span>
                            ) : solicitada ? (
                              <span className="flex items-center gap-1.5 text-xs font-medium text-amber-600">
                                <Check className="size-3.5" />
                                Solicitação já enviada
                              </span>
                            ) : (
                              <button
                                type="button"
                                disabled={solicitandoAcorde !== ""}
                                onClick={() =>
                                  handleSolicitarAcorde(interpretada.acorde)
                                }
                                className="rounded-lg border border-border px-3 py-2 text-xs font-medium transition-colors hover:bg-background disabled:cursor-not-allowed disabled:opacity-50"
                              >
                                {solicitandoAcorde === interpretada.acorde
                                  ? "Enviando..."
                                  : "Solicitar inclusão"}
                              </button>
                            )}
                          </div>
                        );
                      })}
                    </div>
                  )}

                  {cifrasNaLetra.length > 0 && (
                    <p className="text-xs text-muted-foreground">
                      {acordesDesconhecidos.length === 0 &&
                      baixosInvalidos.length === 0 &&
                      baixosDesconhecidos.length === 0
                        ? `${cifrasNaLetra.length} ocorrências identificadas. Todos os acordes e baixos estão disponíveis no catálogo.`
                        : `${cifrasNaLetra.length} ocorrências identificadas. Existem cifras ou baixos que precisam ser corrigidos ou cadastrados.`}
                    </p>
                  )}
                </div>
              </div>
            </section>

            {erro && (
              <p
                role="alert"
                className="rounded-xl border border-destructive/30 bg-destructive/10 px-4 py-3 text-sm text-destructive"
              >
                {erro}
              </p>
            )}

            <button
              type="submit"
              disabled={
                enviando ||
                cifrasNaLetra.length === 0 ||
                acordesDesconhecidos.length > 0 ||
                baixosInvalidos.length > 0 ||
                baixosDesconhecidos.length > 0
              }
              className="flex w-full items-center justify-center gap-2 rounded-xl bg-primary px-6 py-3.5 font-display font-semibold text-primary-foreground transition-opacity hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-50"
            >
              {enviando ? (
                <LoaderCircle className="size-4 animate-spin" />
              ) : (
                <Send className="size-4" />
              )}

              {enviando ? "Enviando contribuição..." : "Enviar contribuição"}
            </button>

            <p className="text-center text-xs text-muted-foreground">
              Sua contribuição será enviada para avaliação e não aparecerá
              imediatamente nas buscas.
            </p>
          </form>
        )}
      </div>
    </main>
  );
}