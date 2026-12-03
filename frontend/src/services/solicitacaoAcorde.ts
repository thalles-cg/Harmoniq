import { obterToken } from "./auth";

const API_URL = import.meta.env["VITE_API_URL"];

export type StatusSolicitacao =
  | "PENDENTE"
  | "APROVADA"
  | "REJEITADA";

export type SolicitacaoAcordeCreate = {
  nome_cifra: string;
};

export type SolicitacaoAcordeAprovacao = {
  codigo: string;
  sufixo: string;
  nome: string;
  descricao: string;
  intervalos: number[];
};

export type SolicitanteResponse = {
  id: number;
  nome: string;
  email: string;
};

export type SolicitacaoAcordeResponse = {
  id: number;
  nome_cifra: string;
  status: StatusSolicitacao;
  motivo_rejeicao: string | null;
  data_envio: string;
  data_avaliacao: string | null;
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

export async function criarSolicitacaoAcorde(
  dados: SolicitacaoAcordeCreate
): Promise<SolicitacaoAcordeResponse> {
  return requisicaoAutenticada(
    "/solicitacoes-acordes/",
    "POST",
    dados
  );
}

export async function listarMinhasSolicitacoesAcordes(): Promise<
  SolicitacaoAcordeResponse[]
> {
  return requisicaoAutenticada("/solicitacoes-acordes/minhas");
}

export async function listarTodasSolicitacoesAcordes(): Promise<
  SolicitacaoAcordeResponse[]
> {
  return requisicaoAutenticada("/solicitacoes-acordes/admin");
}

export async function aprovarSolicitacaoAcorde(
  solicitacaoId: number,
  dados: SolicitacaoAcordeAprovacao
): Promise<SolicitacaoAcordeResponse> {
  return requisicaoAutenticada(
    `/solicitacoes-acordes/${solicitacaoId}/aprovar`,
    "POST",
    dados
  );
}

export async function rejeitarSolicitacaoAcorde(
  solicitacaoId: number,
  motivo: string
): Promise<SolicitacaoAcordeResponse> {
  return requisicaoAutenticada(
    `/solicitacoes-acordes/${solicitacaoId}/rejeitar`,
    "POST",
    { motivo }
  );
}