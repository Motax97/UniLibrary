from flask import Blueprint,session,request,render_template,flash,redirect,url_for,current_app
from db import get_db_connection,sqlite3
import phonenumbers,re,datetime
from phonenumbers.phonenumberutil import region_code_for_country_code
from flask_mail import Message,Mail
from itsdangerous import URLSafeTimedSerializer
from extensions import limiter, mail
from werkzeug.security import generate_password_hash, check_password_hash
from itsdangerous import URLSafeTimedSerializer, SignatureExpired, BadSignature
from datetime import datetime,timedelta

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


MAX_TENTATIVAS = 3
MINUTOS_BLOQUEIO = 15

def get_serializer():
    return URLSafeTimedSerializer(current_app.secret_key)


def obter_paises():
    paises = []
    # Percorre todos os códigos de região suportados
    for region_code in phonenumbers.SUPPORTED_REGIONS:
        if len(region_code) == 2:  # Apenas códigos ISO de 2 letras (PT, BR, AO, etc.)
            indicativo = phonenumbers.country_code_for_region(region_code)
            # Converte código ISO (ex: 'PT') em Emoji de Bandeira ('🇵🇹')
            bandeira = "".join(chr(127397 + ord(c)) for c in region_code.upper())
            paises.append({
                "iso": region_code,
                "bandeira": bandeira,
                "indicativo": f"+{indicativo}"
            })
    # Ordena por código ISO (pode colocar PT no topo se preferir)
    paises.sort(key=lambda x: (x["iso"] != "PT", x["iso"]))
    return paises

def enviar_email_alerta(destinatario, nova_pass_ou_link):
    msg = EmailMessage()
    msg["Subject"] = "Alerta de Segurança: Atividade invulgar na sua conta"
    msg["From"] = "seu_email@dominio.com"
    msg["To"] = destinatario

    corpo = (
        "Alguém tentou aceder à sua conta várias vezes sem sucesso. "
        "Atividade invulgar detetada.\n\n"
        f"Por segurança, a sua palavra-passe foi redefinida.\n"
        "Se não foi você, clique aqui para alterar a palavra-passe: "
        "http://seusite.com"
    )
    msg.set_content(corpo)

    # Exemplo de envio via SMTP (ajuste para o seu servidor de e-mail, ex: Gmail, Outlook)
    with smtplib.SMTP_SSL("https://gmail.com", 465) as smtp:
        smtp.login("seu_email@dominio.com", "sua_senha_de_app")
        smtp.send_message(msg)

def enviar_alerta_seguranca(email_destino):
    # Substitui esta função pela tua lógica de envio de email (ex: Flask-Mail ou smtplib)
    assunto = "Alerta de Segurança: Atividade suspeita na sua conta"
    corpo = (
        f"Detetámos {MAX_TENTATIVAS} tentativas falhadas de início de sessão na sua conta.\n"
        f"Por segurança, o acesso foi bloqueado durante {MINUTOS_BLOQUEIO} minutos.\n"
        "Se não foi você, recomendamos que altere a sua palavra-passe assim que possível."
    )
    print(f"[EMAIL ENVIADO PARA {email_destino}]: {assunto}")

@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
      #  username = request.form['username'].strip()
       # password = request.form['password']

        nome = request.form.get('nome')
        username = request.form.get('username')
        email = request.form.get('email')

        indicativo = request.form.get('indicativo', '').strip()
        numero = request.form.get('telemovel', '').strip().replace(" ", "")
        telemovel_completo = f"{indicativo}{numero}"
        #telemovel_completo = request.form.get('telemovel') # Já vem com indicativo
        vinculo = request.form.get('vinculo')
        curso = request.form.get('curso') # Será vazio ('') se não preenchido
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password') 
        # ... sua lógica de base de dados ...
        if password != confirm_password:
            flash('As palavras-passe não coincidem.', 'error')
            return redirect(url_for('auth.register'))
   
        padrao_pw = r'^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[\W_]).{8,12}$'
        if not re.match(padrao_pw, password):
            flash('A palavra-passe não cumpre todos os requisitos de segurança.', 'error')
            return redirect(url_for('auth.register'))
       
        if not nome or not username or not password or not email or not telemovel_completo or not vinculo:
            flash('Por favor, preencha todos os campos.', 'error')
            return redirect(url_for('auth.register'))

        conn = get_db_connection()
        try:
            existente = conn.execute(
                'SELECT username, email, telemovel FROM requisitante WHERE username = ? OR email = ? OR telemovel = ?',
                (username, email, telemovel_completo)
            ).fetchone()

            if existente:
                if existente['username'] == username:
                    flash('Este nome de utilizador já está em uso.', 'error')
                elif existente['email'] == email:
                    flash('Este e-mail já se encontra registado.', 'error')
                elif existente['telemovel'] == telemovel_completo:
                    flash('Este número de telemóvel já está registado com este indicativo.', 'error')
                return redirect(url_for('auth.register'))

            # 2. Se não houver duplicados, insere na base de dados
            hashed_pw = generate_password_hash(password)

            conn.execute('INSERT INTO requisitante (nome,username,telemovel, email,password,curso,vinculo) VALUES (?,?,?,?,?,?,?)', (nome,username, telemovel_completo,email,hashed_pw,curso,vinculo))
            conn.commit()
            flash('Registo efetuado com sucesso! Faça login.', 'success')
            return redirect(url_for('auth.login'))
        except sqlite3.IntegrityError:
            flash('Este nome de utilizador já existe.', 'error')
        finally:
            conn.close()
    lista_paises = obter_paises()
    return render_template('auth/register.html',paises=lista_paises)


# 1. Rota para pedir o e-mail de recuperação
@auth_bp.route('/recuperar-passe', methods=['GET', 'POST'])
def recuperar_passe():
    if request.method == 'POST':
        email = request.form['email'].strip()
        
        conn = get_db_connection()
        user = conn.execute('SELECT * FROM requisitante WHERE email = ?', (email,)).fetchone()
        conn.close()
        
        if user:
            # Gera um token seguro com o email do utilizador
            token = get_serializer().dumps(email, salt='recuperacao-passe-salt')
            link = url_for('auth.redefinir_passe', token=token, _external=True)
            
            # Prepara e envia o e-mail HTML
            msg = Message('Recuperação de Palavra-passe - BiblioTech', recipients=[email])
            msg.html = render_template('email_recuperacao.html', link=link, nome=user['username'])
            mail.send(msg)
            
        # Por segurança, mostra-se sempre a mesma mensagem mesmo que o email não exista
        flash('Se o e-mail estiver registado, receberá um link para redefinir a palavra-passe.', 'info')
        return redirect(url_for('auth.login'))
        
    return render_template('auth/recuperar_passe.html')


# 2. Rota para validar o token e guardar a nova palavra-passe
@auth_bp.route('/redefinir-passe/<token>', methods=['GET', 'POST'])
def redefinir_passe(token):
    try:
        # O token expira ao fim de 1800 segundos (30 minutos)
        email = get_serializer().loads(token, salt='recuperacao-passe-salt', max_age=1800)
    except SignatureExpired:
        flash('O link de recuperação expirou. Por favor, peça um novo.', 'error')
        return redirect(url_for('auth.recuperar_passe'))
    except BadSignature:
        flash('Link de recuperação inválido.', 'error')
        return redirect(url_for('auth.login'))

    if request.method == 'POST':
        nova_passe = request.form['password']
        confirmar_passe = request.form['confirm_password']
        
        if nova_passe != confirmar_passe:
            flash('As palavras-passe não coincidem.', 'error')
            return render_template('redefinir_passe.html', token=token)
            
        hashed_password = generate_password_hash(nova_passe)
        
        conn = get_db_connection()
        conn.execute('UPDATE requisitante SET password = ? WHERE email = ?', (hashed_password, email))
        conn.commit()
        conn.close()
        
        flash('Palavra-passe atualizada com sucesso! Já pode iniciar sessão.', 'success')
        return redirect(url_for('auth.login'))

    return render_template('redefinir_passe.html', token=token)

@auth_bp.route('/login', methods=['GET', 'POST'])
@limiter.limit("10 per minute", methods=["POST"]) # Trava spam rápido do mesmo IP
def login():
    if request.method == 'POST':
        email = request.form['email'].strip()
        password = request.form['password']

        conn = get_db_connection()
        user = conn.execute('SELECT * FROM requisitante WHERE email = ?', (email,)).fetchone()

        if not user:
            conn.close()
            flash('Credenciais inválidas.', 'error')
            return redirect(url_for('auth.login'))

        # 1. Verifica se a conta está temporariamente bloqueada
        if user['bloqueado_ate']:
            bloqueado_ate = datetime.fromisoformat(user['bloqueado_ate'])
            if datetime.now() < bloqueado_ate:
                conn.close()
                flash(f'Conta bloqueada. Tenta novamente após as {bloqueado_ate.strftime("%H:%M")}.', 'error')
                return redirect(url_for('auth.login'))

        # 2. Verifica a password
        if check_password_hash(user['password'], password):
            # Limpa bloqueios e tentativas após sucesso

            conn.execute(
                'UPDATE requisitante SET tentativas_falhadas = 0, bloqueado_ate = NULL WHERE id_requisitante = ?',
                (user['id_requisitante'],)
            )
            conn.commit()
            conn.close()

            session['user_id'] = user['id_requisitante']
            session['username'] = user['username']
            session['is_admin'] = str(user['is_admin']).lower() in ('1', 'true', 't', 'yes')
            return redirect(url_for('dashboard.dashboard'))

        # 3. Caso de falha: incrementa tentativas na BD
        novas_tentativas = (user['tentativas_falhadas'] or 0) + 1
        
        if novas_tentativas >= MAX_TENTATIVAS:
            bloqueio = (datetime.now() + timedelta(minutes=MINUTOS_BLOQUEIO)).isoformat()
            conn.execute(
                'UPDATE requisitante SET tentativas_falhadas = ?, bloqueado_ate = ? WHERE id_requisitante = ?',
                (novas_tentativas, bloqueio, user['id_requisitante'])
            )
            enviar_alerta_seguranca(email)
            flash(f'Demasiadas tentativas. Conta bloqueada por {MINUTOS_BLOQUEIO} minutos.', 'error')
        else:
            conn.execute(
                'UPDATE requisitante SET tentativas_falhadas = ? WHERE id_requisitante = ?',
                (novas_tentativas, user['id_requisitante'])
            )
            flash('Credenciais inválidas.', 'error')

        conn.commit()
        conn.close()

    return render_template('auth/login.html')


@auth_bp.route('/logout')
def logout():
    session.clear()
    flash('Sessão terminada.', 'success')
    return redirect(url_for('index'))
