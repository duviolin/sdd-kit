# QUICK — <título curto>

- **ID:** <id>
- **Modo:** leve (sdd-quick)
- **Branch:** <fix|chore/slug>
- **Data:** <YYYY-MM-DD>
- **Veredito:** pronto | escalado | bloqueado

> Caminho curto para bug e ajuste pequeno: problema, vermelho, correção, verde, registro.
> Se a mudança crescer (mais de 2 arquivos de código, contrato público, regra nova), escale
> para `sdd-requirements`.

## Problema

<Um parágrafo: o que acontece, o que devia acontecer e como reproduzir.>

**Pronto quando:** <o comportamento observável que prova a correção>.

## Vermelho (antes)

```
$ <comando do teste que reproduz>
<saída falhando>
```

## Correção

| Arquivo | Mudança |
|---------|---------|
| <path>  | <o quê> |

## Verde (depois)

```
$ <mesmo comando + suíte afetada>
<saída passando>
```

## Gates do projeto

- <gate (arquivo)>: <ok / n/a — evidência>

## Registro

- Triagem: <por que coube no modo leve>
- Achados fora do escopo: <viraram item na Fila do state.md | nenhum>
