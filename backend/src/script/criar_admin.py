from getpass import getpass
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from pwdlib import PasswordHash
from src.database import SessionLocal
from src.model.usuario import Usuario

password_hash = PasswordHash.recommended()

def criar_admin():
    print("=== Criação de administrador do HarmoniQ ===\n")

    nome = input("Nome: ").strip()
    email = input("E-mail: ").strip().lower()

    if not nome or not email:
        print("\nNome e e-mail são obrigatórios.")
        return

    if len(nome) > 255 or len(email) > 255:
        print("\nNome ou e-mail excede o limite de caracteres.")
        return

    senha = getpass("Senha: ")
    confirmacao = getpass("Confirme a senha: ")

    if senha != confirmacao:
        print("\nAs senhas não coincidem.")
        return

    if len(senha) < 8:
        print("\nA senha precisa ter pelo menos 8 caracteres.")
        return

    with SessionLocal() as db:
        try:
            usuario_existente = db.scalar(
                select(Usuario).where(Usuario.email == email)
            )

            if usuario_existente:
                if usuario_existente.papel == "ADMIN":
                    print("\nJá existe um administrador com esse e-mail.")
                else:
                    print(
                        "\nJá existe um usuário cadastrado com esse e-mail. "
                        "Nenhuma alteração foi realizada."
                    )
                return

            admin = Usuario(
                nome=nome,
                email=email,
                senha_hash=password_hash.hash(senha),
                papel="ADMIN",
            )

            db.add(admin)
            db.commit()
            db.refresh(admin)

            print("\nAdministrador criado com sucesso!")
            print(f"ID: {admin.id}")
            print(f"Nome: {admin.nome}")
            print(f"E-mail: {admin.email}")
            print(f"Papel: {admin.papel}")

        except IntegrityError:
            db.rollback()
            print("\nNão foi possível criar o administrador. Verifique os dados.")

        except Exception:
            db.rollback()
            raise

if __name__ == "__main__":
    criar_admin()
