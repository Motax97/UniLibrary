from flask import Blueprint,session,request,render_template,flash,redirect,url_for,jsonify
from db import get_db_connection,sqlite3
from routes.multas import sincronizar_multas

notiff_bp = Blueprint("notiff", __name__, url_prefix="/notiff")

@notiff_bp.route('/api/notificacoes/nao_lidas')
def api_nao_lidas():
    if 'user_id' not in session:
        return jsonify({'nao_lidas': 0})
        
    conn = get_db_connection()
    # Importante: chamar sincronizar_multas(conn) aqui para gerar a multa em tempo real!
    sincronizar_multas(conn) 
    
    nao_lidas = conn.execute(
        'SELECT COUNT(*) FROM notificacao WHERE id_requisitante = ? AND lida = 0',
        (session['user_id'],)
    ).fetchone()[0]
    conn.close()
    
    return jsonify({'nao_lidas': nao_lidas})


@notiff_bp.route('/notificacoes')
def notificacoes():
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
        
    conn = get_db_connection()
    user_id = session['user_id']
    
    # Buscar todas as notificações do utilizador (mais recentes primeiro)
    lista_notificacoes = conn.execute('''
        SELECT * FROM notificacao 
        WHERE id_requisitante = ? 
        ORDER BY data_criacao DESC
    ''', (user_id,)).fetchall()
    
    # Marcar todas como lidas ao abrir a página
    conn.execute('UPDATE notificacao SET lida = 1 WHERE id_requisitante = ?', (user_id,))
    conn.commit()
    conn.close()
    
    return render_template('consultas/notificacoes.html', notificacoes=lista_notificacoes)