import { useEffect, useState, useCallback } from "react";
import { X, Sparkles, ListOrdered, LayoutGrid } from "lucide-react";
import { SongResults, type SongSearchResult } from "./SongResults";
import { obterToken } from "@/services/auth";
import {
  buscarAcordes,
  buscarAcordesUsuario,
  type Acorde,
  type AcordeUsuario,
} from "@/services/acorde";

const GRAUS_DISPONIVEIS = [
  "I", "ii", "iii", "IV", "V", "vi", "vii",
  "i", "II", "III", "iv", "v", "VI", "VII"
];

const API_URL = import.meta.env["VITE_API_URL"];

type ManualPanelProps = {
  initialMode?: "exact" | "repertoire";
  initialItems?: string[];
  autoSearch?: boolean;
};

export function ManualPanel({
  initialMode = "exact",
  initialItems = [],
  autoSearch = false,
}: ManualPanelProps) {
  const [mode, setMode] = useState<"exact" | "repertoire">(initialMode);

  const [exactDegrees, setExactDegrees] = useState<string[]>(
    initialMode === "exact" && initialItems.length > 0
      ? initialItems
      : ["I", "V", "VI", "IV"]
  );

  const [repertoireChords, setRepertoireChords] = useState<string[]>(
    initialMode === "repertoire" && initialItems.length > 0
      ? initialItems
      : []
  );

  const [acordesSalvos, setAcordesSalvos] = useState<AcordeUsuario[]>([]);
  const [todosAcordes, setTodosAcordes] = useState<Acorde[]>([]);
  const [carregandoRepertorio, setCarregandoRepertorio] = useState(true);
  const [erroRepertorio, setErroRepertorio] = useState<string | null>(null);

  const [exactSearched, setExactSearched] = useState(false);
  const [repertoireSearched, setRepertoireSearched] = useState(false);

  const [exactSongs, setExactSongs] = useState<SongSearchResult[]>([]);
  const [repertoireSongs, setRepertoireSongs] = useState<SongSearchResult[]>([]);
  const [loading, setLoading] = useState(false);

  const executarBusca = useCallback(
    async (searchMode: "exact" | "repertoire", items: string[]) => {
      if (items.length === 0) return;

      setLoading(true);

      try {
        const params = new URLSearchParams();
        const paramName = searchMode === "exact" ? "graus" : "acordes";

        items.forEach((val) => {
          params.append(paramName, val);
        });

        const endpoint = searchMode === "exact" ? "sequencia" : "repertorio";

        const response = await fetch(
          `${API_URL}/musicas/busca/${endpoint}?${params.toString()}`
        );

        if (!response.ok) throw new Error("Erro ao buscar músicas.");

        if (searchMode === "exact") {
          const data: SongSearchResult[] = await response.json();
          setExactSongs(data);
          setExactSearched(true);
        } else {
          const data: SongSearchResult[] = await response.json();
          setRepertoireSongs(data);
          setRepertoireSearched(true);
        }
      } catch (error) {
        console.error("Erro ao buscar músicas:", error);
      } finally {
        setLoading(false);
      }
    },
    []
  );

  useEffect(() => {
    async function carregarAcordes() {
      try {
        const catalogo = await buscarAcordes();

        setTodosAcordes(catalogo);

        const token = obterToken();

        if (token) {
          const salvos = await buscarAcordesUsuario();

          setAcordesSalvos(salvos);

          if (initialItems.length === 0) {
            setRepertoireChords(
              salvos.map((acorde) => acorde.nome_cifra)
            );
          }
        }
      } catch (error) {
        console.error("Erro ao carregar acordes:", error);
        setErroRepertorio("Não foi possível carregar os acordes.");
      } finally {
        setCarregandoRepertorio(false);
      }
    }

    carregarAcordes();
  }, []);

  useEffect(() => {
    if (initialMode) {
      setMode(initialMode);
    }

    if (initialItems && initialItems.length > 0) {
      if (initialMode === "repertoire") {
        setRepertoireChords(initialItems);
      } else {
        setExactDegrees(initialItems);
      }

      if (autoSearch) {
        executarBusca(initialMode, initialItems);
      }
    }
  }, [initialMode, initialItems, autoSearch, executarBusca]);

  const addItem = (item: string) => {
    if (mode === "exact") {
      setExactDegrees((prev) => [...prev, item]);
    } else {
      setRepertoireChords((prev) => [...prev, item]);
    }
  };

  const removeItem = (index: number) => {
    if (mode === "exact") {
      setExactDegrees((prev) => prev.filter((_, i) => i !== index));
    } else {
      setRepertoireChords((prev) => prev.filter((_, i) => i !== index));
    }
  };

  const alternarAcordeRepertorio = (nomeCifra: string) => {
    setRepertoireChords((atuais) =>
      atuais.includes(nomeCifra)
        ? atuais.filter((acorde) => acorde !== nomeCifra)
        : [...atuais, nomeCifra]
    );
  };

  const handleSearch = () => {
    const items = mode === "exact" ? exactDegrees : repertoireChords;
    executarBusca(mode, items);
  };

  const currentItems = mode === "exact" ? exactDegrees : repertoireChords;

  return (
    <div className="mx-auto w-full max-w-5xl space-y-6 px-4 pb-16 sm:px-6">
      <div className="inline-flex rounded-2xl bg-secondary/70 p-1">
        {(
          [
            {
              id: "exact",
              label: "Sequência Exata",
              hint: "Busca por graus independentes de tom",
              icon: ListOrdered,
            },
            {
              id: "repertoire",
              label: "Meu Repertório",
              hint: "Acordes que eu sei",
              icon: LayoutGrid,
            },
          ] as const
        ).map((tab) => (
          <button
            key={tab.id}
            onClick={() => setMode(tab.id)}
            className={`flex items-center gap-2 rounded-xl px-4 py-2.5 text-sm font-medium transition-colors ${
              mode === tab.id
                ? "bg-[image:var(--gradient-manual)] text-primary-foreground shadow-[var(--shadow-glow-manual)]"
                : "text-muted-foreground hover:text-foreground"
            }`}
          >
            <tab.icon className="size-4" />
            <span className="hidden sm:inline">{tab.label}</span>
            <span className="sm:hidden">{tab.label.split(" ")[0]}</span>
          </button>
        ))}
      </div>

      <p className="text-sm text-muted-foreground">
        {mode === "exact"
          ? "Buscamos músicas com essa progressão de graus."
          : "Buscamos músicas que usem apenas os acordes selecionados."}
      </p>

      <div className="glass space-y-5 rounded-2xl p-5">
        <div className="sticky top-0 z-30 rounded-xl border-b border-border bg-[color-mix(in_oklab,var(--card)_85%,var(--background))] p-3 shadow-sm">
          <p className="mb-2 text-xs tracking-wide text-muted-foreground uppercase">
            {mode === "exact" ? "Sequência de Graus Selecionada" : "Meus acordes"}
          </p>

          <div className="flex min-h-12 flex-wrap items-center gap-2 rounded-xl border border-dashed border-border p-3">
            {currentItems.length === 0 && (
              <span className="text-sm text-muted-foreground">
                Nenhum item selecionado ainda.
              </span>
            )}

            {currentItems.map((item, i) => (
              <span
                key={`${item}-${i}`}
                className="flex items-center gap-2 rounded-full bg-[image:var(--gradient-manual)] px-3 py-1.5 text-sm font-medium text-primary-foreground"
              >
                {item}
                <button
                  onClick={() => removeItem(i)}
                  aria-label={`Remover ${item}`}
                >
                  <X className="size-3.5 opacity-80 hover:opacity-100" />
                </button>
              </span>
            ))}
          </div>
        </div>

        {mode === "exact" ? (
          <div className="rounded-xl border border-border bg-background/40 p-4">
            <p className="mb-3 text-xs tracking-wide text-muted-foreground uppercase">
              Clique nos graus para montar a sequência:
            </p>

            <div className="flex flex-wrap gap-2">
              {GRAUS_DISPONIVEIS.map((grau) => (
                <button
                  key={grau}
                  onClick={() => addItem(grau)}
                  className="rounded-lg bg-secondary px-4 py-2 font-display text-sm font-semibold text-secondary-foreground transition-colors hover:bg-violet/40 hover:text-foreground"
                >
                  {grau}
                </button>
              ))}
            </div>
          </div>
        ) : (
          <div className="space-y-5">
            <div className="rounded-xl border border-border bg-background/40 p-4">
              <p className="mb-3 text-xs tracking-wide text-muted-foreground uppercase">
                Acordes salvos no seu perfil
              </p>

              {carregandoRepertorio ? (
                <p className="py-4 text-center text-sm text-muted-foreground">
                  Carregando seus acordes...
                </p>
              ) : erroRepertorio ? (
                <p className="py-4 text-center text-sm text-destructive">
                  {erroRepertorio}
                </p>
              ) : acordesSalvos.length === 0 ? (
                <p className="text-sm text-muted-foreground">
                  Você ainda não cadastrou acordes no perfil.
                </p>
              ) : (
                <div className="flex flex-wrap gap-2">
                  {acordesSalvos.map((acorde) => {
                    const selecionado = repertoireChords.includes(acorde.nome_cifra);

                    return (
                      <button
                        key={acorde.id}
                        type="button"
                        onClick={() => alternarAcordeRepertorio(acorde.nome_cifra)}
                        className={`rounded-lg px-4 py-2 text-sm font-semibold transition-colors ${
                          selecionado
                            ? "bg-[image:var(--gradient-manual)] text-primary-foreground"
                            : "bg-secondary text-secondary-foreground hover:bg-violet/40"
                        }`}
                      >
                        {acorde.nome_cifra}
                      </button>
                    );
                  })}
                </div>
              )}
            </div>

            <div className="rounded-xl border border-border bg-background/40 p-4">
              <p className="mb-3 text-xs tracking-wide text-muted-foreground uppercase">
                Adicionar outros acordes
              </p>

              {carregandoRepertorio ? (
                <p className="py-4 text-center text-sm text-muted-foreground">
                  Carregando catálogo de acordes...
                </p>
              ) : (
                <div className="space-y-5">
                  {Object.entries(
                    todosAcordes
                      .filter(
                        (acorde) =>
                          !acordesSalvos.some((salvo) => salvo.id === acorde.id)
                      )
                      .reduce<Record<string, Acorde[]>>((grupos, acorde) => {
                        const fundamental = acorde.nota_fundamental;

                        if (!grupos[fundamental]) {
                          grupos[fundamental] = [];
                        }

                        grupos[fundamental].push(acorde);

                        return grupos;
                      }, {})
                  )
                    .sort(([a], [b]) => {
                      const ordemNotas = [
                        "C", "C#", "D", "D#", "E", "F",
                        "F#", "G", "G#", "A", "A#", "B",
                      ];

                      return ordemNotas.indexOf(a) - ordemNotas.indexOf(b);
                    })
                    .map(([fundamental, acordes]) => (
                      <div key={fundamental}>
                        <p className="mb-2 font-display text-sm font-semibold text-muted-foreground">
                          {fundamental}
                        </p>

                        <div className="flex flex-wrap gap-2">
                          {acordes.map((acorde) => {
                            const selecionado = repertoireChords.includes(
                              acorde.nome_cifra
                            );

                            return (
                              <button
                                key={acorde.id}
                                type="button"
                                onClick={() =>
                                  alternarAcordeRepertorio(acorde.nome_cifra)
                                }
                                className={`rounded-lg px-4 py-2 text-sm font-semibold transition-colors ${
                                  selecionado
                                    ? "bg-[image:var(--gradient-manual)] text-primary-foreground"
                                    : "bg-secondary text-secondary-foreground hover:bg-violet/40"
                                }`}
                              >
                                {acorde.nome_cifra}
                              </button>
                            );
                          })}
                        </div>
                      </div>
                    ))}
                </div>
              )}
            </div>
          </div>
        )}

        <button
          onClick={handleSearch}
          disabled={
            loading ||
            currentItems.length === 0 ||
            (mode === "repertoire" && carregandoRepertorio)
          }
          className="flex w-full items-center justify-center gap-2 rounded-xl bg-[image:var(--gradient-manual)] px-6 py-3.5 font-display font-semibold text-primary-foreground shadow-[var(--shadow-glow-manual)] transition-transform hover:scale-[1.01] disabled:cursor-not-allowed disabled:opacity-50"
        >
          <Sparkles className="size-4" />
          {loading
            ? "Buscando..."
            : mode === "exact"
              ? "Buscar Músicas por Graus"
              : "Buscar Músicas no Meu Repertório"}
        </button>
      </div>

      {mode === "exact" && exactSearched && (
        <SongResults
          songs={exactSongs}
          searchedSequence={exactDegrees}
          tone="manual"
        />
      )}

      {mode === "repertoire" && repertoireSearched && (
        <SongResults songs={repertoireSongs} tone="manual" />
      )}
    </div>
  );
}