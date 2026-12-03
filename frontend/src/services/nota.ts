const API_URL = import.meta.env["VITE_API_URL"];

export type Nota = {
  id: number;
  nome: string;
  pitch_class: number;
};

export async function buscarNotas(): Promise<Nota[]> {
  const response = await fetch(`${API_URL}/notas/`);

  if (!response.ok) {
    throw new Error("Erro ao carregar catálogo de notas.");
  }

  return response.json();
}