import { useEffect, useState } from "react";
import { createFileRoute, Link, useNavigate } from "@tanstack/react-router";
import { ArrowLeft, Check, LoaderCircle, LogOut, Music, Plus } from "lucide-react";

import { buscarUsuarioAutenticado, logout } from "@/services/auth";
import {
  adicionarAcordeUsuario,
  buscarAcordes,
  buscarAcordesUsuario,
  removerAcordeUsuario,
  type Acorde,
  type AcordeUsuario,
} from "@/services/acorde";

export const Route = createFileRoute("/perfil")({
  head: () => ({
    meta: [
      { title: "Meu perfil — HarmoniQ" },
      {
        name: "description",
        content: "Visualize os dados da sua conta no HarmoniQ.",
      },
    ],
  }),
  component: Perfil,
});

type Usuario = {
  id: number;
  nome: string;
  email: string;
};

function Perfil() {
  const navigate = useNavigate();

  const [usuario, setUsuario] = useState<Usuario | null>(null);
  const [carregando, setCarregando] = useState(true);

  const [acordes, setAcordes] = useState<Acorde[]>([]);
  const [acordesUsuario, setAcordesUsuario] = useState<AcordeUsuario[]>([]);
  const [carregandoAcordes, setCarregandoAcordes] = useState(true);
  const [alterandoAcordeId, setAlterandoAcordeId] = useState<number | null>(null);
  const [erroAcordes, setErroAcordes] = useState<string | null>(null);

  useEffect(() => {
    async function carregarUsuario() {
      const dados = await buscarUsuarioAutenticado();

      if (dados === null) {
        await navigate({
          to: "/login",
        });

        return;
      }

      setUsuario(dados);
      setCarregando(false);
    }

    carregarUsuario();
  }, [navigate]);

  useEffect(() => {
    if (!usuario) return;

    async function carregarAcordes() {
      try {
        const [catalogo, acordesSalvos] = await Promise.all([
          buscarAcordes(),
          buscarAcordesUsuario(),
        ]);

        setAcordes(catalogo);
        setAcordesUsuario(acordesSalvos);
      } catch {
        setErroAcordes("Não foi possível carregar seus acordes.");
      } finally {
        setCarregandoAcordes(false);
      }
    }

    carregarAcordes();
  }, [usuario]);

  async function alternarAcorde(acordeId: number) {
    const jaSelecionado = acordesUsuario.some(
      (acorde) => acorde.id === acordeId
    );

    setErroAcordes(null);
    setAlterandoAcordeId(acordeId);

    try {
      if (jaSelecionado) {
        await removerAcordeUsuario(acordeId);

        setAcordesUsuario((atuais) =>
          atuais.filter((acorde) => acorde.id !== acordeId)
        );
      } else {
        const novoAcorde = await adicionarAcordeUsuario(acordeId);

        setAcordesUsuario((atuais) => {
          if (atuais.some((acorde) => acorde.id === novoAcorde.id)) {
            return atuais;
          }

          return [...atuais, novoAcorde];
        });
      }
    } catch {
      setErroAcordes("Não foi possível atualizar seus acordes. Tente novamente.");
    } finally {
      setAlterandoAcordeId(null);
    }
  }

  function handleLogout() {
    logout();

    navigate({
      to: "/",
    });
  }

  const acordesPorFundamental = acordes.reduce<Record<string, Acorde[]>>(
    (grupos, acorde) => {
      const fundamental = acorde.nota_fundamental;

      if (!grupos[fundamental]) {
        grupos[fundamental] = [];
      }

      grupos[fundamental].push(acorde);

      return grupos;
    },
    {}
  );

  if (carregando) {
    return (
      <main className="grid min-h-dvh place-items-center bg-background font-sans text-foreground">
        <p className="text-sm text-muted-foreground">
          Carregando perfil...
        </p>
      </main>
    );
  }

  if (!usuario) {
    return null;
  }

  return (
    <main className="min-h-dvh bg-background font-sans text-foreground">
      <div className="mx-auto flex min-h-dvh w-full max-w-2xl flex-col px-6 py-6">
        <header className="flex items-center justify-between">
          <Link
            to="/"
            className="flex items-center gap-2 rounded-full bg-background/50 px-4 py-2 text-sm font-medium backdrop-blur-md transition-colors hover:bg-background/70"
          >
            <ArrowLeft className="size-4" />
            Voltar
          </Link>

          <div className="flex items-center gap-2 rounded-full bg-background/50 px-4 py-2 backdrop-blur-md">
            <Music className="size-4 text-emerald" />
            <span className="font-display text-sm font-semibold tracking-tight">
              HarmoniQ
            </span>
          </div>
        </header>

        <section className="flex flex-1 flex-col justify-center py-10">
          <div className="mb-8">
            <h1 className="font-display text-3xl font-bold">
              Meu perfil
            </h1>

            <p className="mt-2 text-sm text-muted-foreground">
              Informações da sua conta no HarmoniQ.
            </p>
          </div>

          <div className="glass rounded-2xl p-6">
            <div className="space-y-5">
              <div>
                <p className="text-sm text-muted-foreground">Nome</p>
                <p className="mt-1 font-medium">{usuario.nome}</p>
              </div>

              <div>
                <p className="text-sm text-muted-foreground">E-mail</p>
                <p className="mt-1 font-medium">{usuario.email}</p>
              </div>

              <button
                type="button"
                onClick={handleLogout}
                className="flex w-full items-center justify-center gap-2 rounded-xl bg-primary px-4 py-3 text-sm font-semibold text-primary-foreground transition-opacity hover:opacity-90"
              >
                <LogOut className="size-4" />
                Sair da conta
              </button>
            </div>
          </div>

          <div className="mb-4 mt-10">
            <h2 className="font-display text-xl font-bold">
              Meus acordes
            </h2>

            <p className="mt-2 text-sm text-muted-foreground">
              Selecione os acordes que você já sabe tocar. Eles ficarão
              salvos no seu perfil.
            </p>

            <p className="mt-3 text-sm font-medium text-emerald">
              {acordesUsuario.length}{" "}
              {acordesUsuario.length === 1 ? "acorde selecionado" : "acordes selecionados"}
            </p>
          </div>

          <div className="glass rounded-2xl p-6">
            {carregandoAcordes ? (
              <div className="flex items-center justify-center gap-2 py-8 text-sm text-muted-foreground">
                <LoaderCircle className="size-4 animate-spin" />
                Carregando acordes...
              </div>
            ) : erroAcordes && acordes.length === 0 ? (
              <p className="py-6 text-center text-sm text-destructive">
                {erroAcordes}
              </p>
            ) : (
              <div className="space-y-6">
                {Object.entries(acordesPorFundamental).map(
                  ([fundamental, acordesGrupo]) => (
                    <div key={fundamental}>
                      <h3 className="mb-3 text-sm font-semibold text-muted-foreground">
                        {fundamental}
                      </h3>

                      <div className="flex flex-wrap gap-2">
                        {acordesGrupo.map((acorde) => {
                          const selecionado = acordesUsuario.some(
                            (item) => item.id === acorde.id
                          );

                          const alterando = alterandoAcordeId === acorde.id;

                          return (
                            <button
                              key={acorde.id}
                              type="button"
                              disabled={alterandoAcordeId !== null}
                              onClick={() => alternarAcorde(acorde.id)}
                              aria-pressed={selecionado}
                              title={acorde.nome_extenso}
                              className={`flex min-w-16 items-center justify-center gap-1.5 rounded-xl border px-3 py-2 text-sm font-medium transition-colors disabled:cursor-not-allowed disabled:opacity-60 ${
                                selecionado
                                  ? "border-emerald/40 bg-emerald/10 text-emerald"
                                  : "border-border bg-background/50 text-foreground hover:border-emerald/40 hover:bg-emerald/5"
                              }`}
                            >
                              {alterando ? (
                                <LoaderCircle className="size-3.5 animate-spin" />
                              ) : selecionado ? (
                                <Check className="size-3.5" />
                              ) : (
                                <Plus className="size-3.5" />
                              )}

                              {acorde.nome_cifra}
                            </button>
                          );
                        })}
                      </div>
                    </div>
                  )
                )}
              </div>
            )}

            {erroAcordes && acordes.length > 0 && (
              <p className="mt-4 text-sm text-destructive">
                {erroAcordes}
              </p>
            )}
          </div>
        </section>
      </div>
    </main>
  );
}
