
document.addEventListener("DOMContentLoaded", function() {
        const toasts = document.querySelectorAll('.flash-toast');
        
        toasts.forEach(function(toast) {
            // Espera 4 segundos (4000ms) antes de começar a desaparecer
            setTimeout(function() {
                toast.classList.add('fade-out');
                
                // Remove o elemento do HTML depois da transição terminar (400ms)
                setTimeout(function() {
                    toast.remove();
                }, 400);
            }, 4000);
        });
    });

/*

<script>
    function verificarNotificacoes() {
        fetch()
            .then(response => response.json())
            .then(data => {
                const badge = document.getElementById('badge-notificacoes');
                if (data.nao_lidas > 0) {
                    badge.textContent = data.nao_lidas;
                    badge.style.display = 'inline-block';
                } else {
                    badge.style.display = 'none';
                }
            })
            .catch(err => console.error('Erro ao verificar notificações:', err));
    }

    // Executa a cada 1000 milissegundos (1 segundo)
    setInterval(verificarNotificacoes, 1000);
</script>
*/