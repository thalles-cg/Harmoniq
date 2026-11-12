import { obterToken } from "./auth";

const API_URL = import.meta.env["VITE_API_URL"];

export type Acorde = {
  id: number;
  nome_cifra: string;
  nome_extenso: string;
  nota_fundamental_id: number;
  nota_fundamental: string;
  qualidade: string;
  notas: number[];
};

export type AcordeUsuario = {
  id: number;
  nome_cifra: string;
};

async function requisicaoAutenticada(
  endpoint: string,
  method: string = "GET"
) {
  const token = obterToken();

  if (!token) {
    throw new Error("Usuário não autenticado.");
  }

  const response = await fetch(`${API_URL}${endpoint}`, {
    method,
    headers: {
      Authorization: `Bearer ${token}`,
    },
  });

  if (!response.ok) {
    throw new Error("Erro ao realizar operação com os acordes.");
  }

  if (response.status === 204) {
    return null;
  }

  return response.json();
}

export async function buscarAcordes(): Promise<Acorde[]> {
  const response = await fetch(`${API_URL}/acordes/`);

  if (!response.ok) {
    throw new Error("Erro ao carregar catálogo de acordes.");
  }

  return response.json();
}

export async function buscarAcordesUsuario(): Promise<AcordeUsuario[]> {
  return requisicaoAutenticada("/usuarios/me/acordes");
}

export async function adicionarAcordeUsuario(
  acordeId: number
): Promise<AcordeUsuario> {
  return requisicaoAutenticada(
    `/usuarios/me/acordes/${acordeId}`,
    "POST"
  );
}

export async function removerAcordeUsuario(
  acordeId: number
): Promise<void> {
  await requisicaoAutenticada(
    `/usuarios/me/acordes/${acordeId}`,
    "DELETE"
  );
}
