from flask import Blueprint,session,request,render_template,flash,redirect,url_for,current_app
from db import get_db_connection,sqlite3
from werkzeug.utils import secure_filename
import os, uuid,string,re


perfil_bp = Blueprint("perfil", __name__, url_prefix="/perfil")

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'webp','jfif','avif'}


def extensao_permitida(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def validar_password(password, min_len=8):
    """Verifica tamanho mínimo, 1 maiúscula, 1 minúscula e 1 carácter especial."""
    if len(password) < min_len:
        return False, f"A palavra-passe deve ter pelo menos {min_len} caracteres."
    if not re.search(r"[A-Z]", password):
        return False, "A palavra-passe deve conter pelo menos uma letra maiúscula."
    if not re.search(r"[a-z]", password):
        return False, "A palavra-passe deve conter pelo menos uma letra minúscula."
    if not re.search(r"[!@#$%^&*(),.?\":{}|<>_\-+=\[\]\\\/~`]", password):
        return False, "A palavra-passe deve conter pelo menos um carácter especial."
    return True, ""

@perfil_bp.route('/perfil', methods=['GET', 'POST'])
def editar_perfil():
    # Verifica se o utilizador está autenticado
    if 'user_id' not in session:
        return redirect(url_for('login'))

    id_user = session['user_id']
    conn = get_db_connection() # Substitui pela tua função de ligação à BD
    cursor = conn.cursor() # dictionary=True para MySQL; usa row_factory se for SQLite

    # 1. Obter dados atuais do utilizador
    cursor.execute("SELECT * FROM requisitante WHERE id_requisitante = ?", (id_user,))
    row = cursor.fetchone()
    user = dict(row) if row else {}

    if request.method == 'POST':
        nome = request.form.get('nome', '').strip()
        email = request.form.get('email', '').strip()
        telemovel = request.form.get('telemovel', '').strip()
        nova_password = request.form.get('nova_password', '')
        confirmar_password = request.form.get('confirmar_password', '')
        remover_foto = request.form.get('remover_foto') == '1'

        # --- Validação de Password ---
        password_hash = user['password']
        if nova_password:
            if nova_password != confirmar_password:
                flash("As palavras-passe não coincidem.", "erro")
                return render_template('perfil.html', user=user)
            
            valida, msg_erro = validar_password(nova_password, min_len=8)
            if not valida:
                flash(msg_erro, "erro")
                return render_template('perfil.html', user=user)
            
            password_hash = generate_password_hash(nova_password)

        # --- Gestão da Foto de Perfil ---
        foto_atual = user.get('foto')
        pasta_perfis = current_app.config['UPLOAD_FOLDER_PERFIS']

        # Caso 1: Remover foto existente
        if remover_foto and foto_atual:
            caminho_antigo = os.path.join(pasta_perfis, foto_atual)
            if os.path.exists(caminho_antigo):
                os.remove(caminho_antigo)
            foto_atual = None

        # Caso 2: Upload de nova foto (substitui a antiga se existir)
        if 'foto_perfil' in request.files:
            ficheiro = request.files['foto_perfil']
            if ficheiro and ficheiro.filename != '':
                if extensao_permitida(ficheiro.filename):
                    # Apaga a antiga se existir
                    if foto_atual:
                        caminho_antigo = os.path.join(pasta_perfis, foto_atual)
                        if os.path.exists(caminho_antigo):
                            os.remove(caminho_antigo)
                    
                    # Gera nome único para evitar conflitos de cache/ficheiros
                    ext = ficheiro.filename.rsplit('.', 1)[1].lower()
                    novo_nome = f"{uuid.uuid4().hex}.{ext}"
                    ficheiro.save(os.path.join(pasta_perfis, novo_nome))
                    foto_atual = novo_nome
                else:
                    flash("Formato de imagem inválido. Usa PNG, JPG ou WEBP.", "erro")
                    return render_template('consultas/perfil.html', user=user)

        # --- Atualizar Base de Dados ---
        try:
            sql = """
                UPDATE requisitante 
                SET nome = ?, email = ?, telemovel = ?, password = ?, foto = ?
                WHERE id_requisitante = ?
            """
            cursor.execute(sql, (nome, email, telemovel, password_hash, foto_atual, id_user))
            conn.commit()

            # Atualiza também a sessão caso uses estes dados na navbar
            session['nome'] = nome
            session['foto_perfil'] = foto_atual

            flash("Perfil atualizado com sucesso!", "sucesso")
            return redirect(url_for('perfil.editar_perfil'))
        except Exception as e:
            conn.rollback()
            flash(f"Erro ao atualizar perfil: {e}", "erro")
        finally:
            conn.close()

    conn.close()
    return render_template('consultas/perfil.html', user=user)