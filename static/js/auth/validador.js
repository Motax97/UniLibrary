  const passwordInput = document.getElementById('password');
    const confirmInput = document.getElementById('confirm_password');
    const submitBtn = document.getElementById('submitBtn');
    const matchMessage = document.getElementById('match-message');

    const rules = {
        length: { el: document.getElementById('rule-length'), text: 'Entre 8 e 12 caracteres', test: (pw) => pw.length >= 8 && pw.length <= 12 },
        upper:  { el: document.getElementById('rule-upper'),  text: 'Pelo menos uma letra maiúscula', test: (pw) => /[A-Z]/.test(pw) },
        lower:  { el: document.getElementById('rule-lower'),  text: 'Pelo menos uma letra minúscula', test: (pw) => /[a-z]/.test(pw) },
        digit:  { el: document.getElementById('rule-digit'),  text: 'Pelo menos um dígito (0-9)', test: (pw) => /[0-9]/.test(pw) },
        special:{ el: document.getElementById('rule-special'),text: 'Pelo menos um caráter especial (!@#$%...)', test: (pw) => /[^A-Za-z0-9]/.test(pw) }
    };

    function validateForm() {
        const pw = passwordInput.value;
        const confirmPw = confirmInput.value;
        let allRulesValid = true;

        // Validar cada critério
        for (const key in rules) {
            const rule = rules[key];
            const passed = rule.test(pw);
            rule.el.className = passed ? 'valid' : 'invalid';
            rule.el.textContent = (passed ? '✔ ' : '✖ ') + rule.text;
            if (!passed) allRulesValid = false;
        }

        // Validar coincidência das palavras-passe
        let passwordsMatch = false;
        if (confirmPw.length === 0) {
            matchMessage.textContent = '';
        } else if (pw === confirmPw) {
            matchMessage.textContent = '✔ As palavras-passe coincidem';
            matchMessage.className = 'valid';
            passwordsMatch = true;
        } else {
            matchMessage.textContent = '✖ As palavras-passe não coincidem';
            matchMessage.className = 'invalid';
        }

        // Ativar botão apenas se tudo estiver válido
        submitBtn.disabled = !(allRulesValid && passwordsMatch);
    }

    passwordInput.addEventListener('input', validateForm);
    confirmInput.addEventListener('input', validateForm);