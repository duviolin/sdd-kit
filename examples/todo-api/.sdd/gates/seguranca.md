---
name: Segurança (P7)
phases: [acceptance, quick]
blocking: true
---

# Gate — Segurança

> Exemplo de extensão do projeto: o mesmo papel do checklist P7 do Clave. O sdd-kit aplica este
> checklist no aceite e no modo leve sem que ninguém edite o kit.

- [ ] Toda entrada externa (corpo, caminho, query) é validada antes de chegar ao domínio.
- [ ] Nenhum segredo, token ou senha no código ou nos testes.
- [ ] Respostas de erro não expõem detalhe interno (stack trace, caminho de arquivo).
