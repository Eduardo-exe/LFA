# Conversor AFN → AFD

Aplicação web para conversão de Autômatos Finitos Não-Determinísticos (AFN) em Autômatos Finitos Determinísticos (AFD) utilizando o método da **Construção de Subconjuntos**.

Desenvolvido para a 3ª Avaliação da disciplina de **Linguagens Formais e Autômatos (LFA)**.

## Funcionalidades

- Conversão AFN → AFD pelo algoritmo de Construção de Subconjuntos
- Suporte a transições vazias (ε / λ)
- Visualização dos grafos do AFN e do AFD em SVG
- Tabela de transição do AFD resultante
- Passo a passo detalhado da construção
- Simulador de cadeias (testa palavras tanto no AFN quanto no AFD)
- Validação das restrições do trabalho (máx. 4 estados, 8 transições, 3 símbolos)

## Como executar

```bash
python3 server.py
```

Acesse em [http://localhost:8080](http://localhost:8080).

## Testes

```bash
python3 -m unittest discover -v
```
