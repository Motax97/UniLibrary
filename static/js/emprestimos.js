const starsContainer = document.getElementById('starsContainer');
const starsFill = document.getElementById('starsFill');
const ratingValue = document.getElementById('ratingValue');
const inputClassificacao = document.getElementById('inputClassificacao');

// Função auxiliar para calcular o degradé de Vermelho (1.0) a Verde Escuro (5.0)
function atualizarCorNota(nota) {
  // Normaliza a nota de [1.0, 5.0] para uma escala de [0, 1]
  const progresso = (nota - 1) / 4; 
  
  // Tonalidade (Hue): 0 (vermelho) até 130 (verde)
  const hue = progresso * 130;
  
  // Luminosidade (Lightness): começa em 48% (vermelho vivo) e escurece até 28% (verde escuro)
  const lightness = 48 - (progresso * 20);
  
  ratingValue.style.color = `hsl(${hue}, 85%, ${lightness}%)`;
}

// Calcula estrelas parciais em incrementos de 0.5 ao clicar/mover
starsContainer.addEventListener('click', function(e) {
    const rect = starsContainer.getBoundingClientRect();
    const clickX = e.clientX - rect.left;
    const rawRating = (clickX / rect.width) * 5;
    // Arredonda para o meio ponto mais próximo (mínimo 1.0, máximo 5.0)
    const steppedRating = Math.max(1, Math.min(5, Math.ceil(rawRating * 2) / 2));
    
    starsFill.style.width = (steppedRating / 5) * 100 + '%';
    ratingValue.textContent = steppedRating.toFixed(1);
    inputClassificacao.value = steppedRating;

    atualizarCorNota(steppedRating);
});

function abrirModalFeedback(idLivro, tituloLivro, capaLivro) {
    document.getElementById('modalIdLivro').value = idLivro;
    document.getElementById('modalLivroTitulo').textContent = tituloLivro || 'Livro devolvido';

    const imgCapa = document.getElementById('modalLivroCapa');
    if (capaLivro) {
        imgCapa.src = capaLivro;
        imgCapa.style.display = 'block'; // Mostra a imagem se existir
    } else {
        imgCapa.style.display = 'none';  // Esconde se não houver capa
    }
    document.getElementById('modalFeedback').style.display = 'flex';
}

function fecharModalFeedback() {
    document.getElementById('modalFeedback').style.display = 'none';
}

// Abre automaticamente se vier do redirecionamento após devolução
document.addEventListener('DOMContentLoaded', function() {
    const urlParams = new URLSearchParams(window.location.search);
    const livroFeedbackId = urlParams.get('abrir_feedback_livro');
    if (livroFeedbackId) {
        abrirModalFeedback(livroFeedbackId, '');
        // Limpa o parâmetro da URL para não reabrir se o utilizador fizer refresh (F5)
        window.history.replaceState({}, document.title, window.location.pathname);
    }
});