import { obterToken } from "./auth";

const API_URL = import.meta.env["VITE_API_URL"];

export type StatusSolicitacao =
  | "PENDENTE"
  | "APROVADA"
  | "REJEITADA";

export type SolicitanteResponse = {
  id: number;
  nome: string;
  email: string;
};

export type SolicitacaoMusicaAcordeCreate = {
  acorde_id?: number | null;
  solicitacao_acorde_id?: number | null;
  nota_baixo_id: number | null;
};

export type SolicitacaoMusicaCreate = {
  titulo: string;
  artista_nome: string;
  letra: string;
  tom: string | null;
  acordes: SolicitacaoMusicaAcordeCreate[];
};

export type SolicitacaoMusicaResponse = {
  id: number;
  titulo: string;
  artista_nome: string;
  letra: string;
  tom: string | null;
  status: StatusSolicitacao;
  motivo_rejeicao: string | null;
  data_envio: string;
  data_avaliacao: string | null;
  acordes: {
    posicao: number;
    acorde_id: number | null;
    solicitacao_acorde_id: number | null;
    nota_baixo_id: number | null;
    acorde: {
      id: number;
      nome_cifra: string;
    } | null;
    solicitacao_acorde: {
      id: number;
      nome_cifra: string;
      status: StatusSolicitacao;
      acorde_id: number | null;
    } | null;
    nota_baixo: {
      id: number;
      nome: string;
    } | null;
  }[];
  usuario: SolicitanteResponse;
};

async function requisicaoAutenticada(
  endpoint: string,
  method: string = "GET",
  body?: unknown
) {
  const token = obterToken();

  if (!token) {
    throw new Error("Você precisa estar autenticado.");
  }

  const response = await fetch(`${API_URL}${endpoint}`, {
    method,
    headers: {
      Authorization: `Bearer ${token}`,
      ...(body !== undefined
        ? { "Content-Type": "application/json" }
        : {}),
    },
    ...(body !== undefined
      ? { body: JSON.stringify(body) }
      : {}),
  });

  if (!response.ok) {
    const erro = await response.json().catch(() => null);

    throw new Error(
      erro?.detail || "Não foi possível realizar a operação."
    );
  }

  if (response.status === 204) {
    return null;
  }

  return response.json();
}

export async function criarSolicitacaoMusica(
  dados: SolicitacaoMusicaCreate
): Promise<SolicitacaoMusicaResponse> {
  return requisicaoAutenticada(
    "/solicitacoes-musicas/",
    "POST",
    dados
  );
}

export async function listarTodasSolicitacoesMusicas(): Promise<
  SolicitacaoMusicaResponse[]
> {
  return requisicaoAutenticada("/solicitacoes-musicas/admin");
}

export async function aprovarSolicitacaoMusica(
  solicitacaoId: number
): Promise<SolicitacaoMusicaResponse> {
  return requisicaoAutenticada(
    `/solicitacoes-musicas/${solicitacaoId}/aprovar`,
    "POST"
  );
}

export async function rejeitarSolicitacaoMusica(
  solicitacaoId: number,
  motivo: string
): Promise<SolicitacaoMusicaResponse> {
  return requisicaoAutenticada(
    `/solicitacoes-musicas/${solicitacaoId}/rejeitar`,
    "POST",
    { motivo }
  );
}