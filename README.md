<p align="center">
  <b>🌐 Choose your language · Escolha o idioma</b><br/><br/>
  <img src="https://img.shields.io/badge/✓_Português-atual-1F6FEB?style=for-the-badge" alt="Português (atual)"/>
  <a href="README.en.md"><img src="https://img.shields.io/badge/English-read_in_English_→-2EA043?style=for-the-badge" alt="Read in English"/></a>
</p>

<div align="center">

# 🧾 Orçamentos de Venda de Sobras

![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white)
![PySide6](https://img.shields.io/badge/PySide6-Qt_for_Python-41CD52?style=for-the-badge&logo=qt&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-003B57?style=for-the-badge&logo=sqlite&logoColor=white)
![Pytest](https://img.shields.io/badge/Testes-74_passando-0A9EDC?style=for-the-badge&logo=pytest&logoColor=white)
![Ruff](https://img.shields.io/badge/Ruff-lint-D7FF64?style=for-the-badge&logo=ruff&logoColor=black)
![Claude Code](https://img.shields.io/badge/Feito_com-Claude_Code-D97757?style=for-the-badge&logo=anthropic&logoColor=white)

**Programa desktop que monta o orçamento de cada cliente a partir do estoque de sobras:
acha o lote, calcula o preço pela margem do cliente, avisa quando a negociação passa do limite
e gera a capa em PDF.**

</div>

---

## 📑 Navegação

[Visão geral](#-visão-geral) · [Em números](#-em-números) · [Telas](#-telas) · [Funcionalidades](#-funcionalidades) · [Como o preço é calculado](#-como-o-preço-é-calculado) · [Arquitetura](#-arquitetura) · [Modelo de dados](#-modelo-de-dados) · [Como foi desenvolvido](#-como-foi-desenvolvido)

---

## 🎯 Visão geral

| ❌ Problema | 💡 Solução | ✅ Resultado |
|---|---|---|
| O orçamento era montado numa planilha com dezenas de buscas encadeadas, fórmulas apontando para outra pasta de trabalho e data de entrada trazida errada | Programa próprio que lê o estoque exportado do ERP e a tabela de margens por cliente, e calcula tudo numa regra única e testada | Orçamento numerado, preço sempre conferido contra o limite de desconto, capa em PDF pronta e histórico guardado |
| A mesma bobina aparece em várias linhas do estoque (cortada em larguras diferentes) e a busca pegava a primeira | Regra de escolha da linha: largura digitada → menor linha que cobre o pedido → maior disponível → o vendedor escolhe | Nunca soma linhas nem mistura medidas de lotes diferentes |
| Qualquer pessoa podia alterar a margem de um cliente sem rastro | Margem editável na tela, com **versão + quem salvou + quando** | Toda mudança tem autoria e conflito de edição é detectado |

```mermaid
mindmap
  root((Orçamentos<br/>de sobras))
    Entrada
      Estoque do ERP
      Margem por cliente
    Regras
      Lote repetido
      Custo e ICMS
      Frete e prazo
      Margem de negociação
    Saída
      Orçamento numerado
      Capa em PDF
      Histórico e Lixeira
    Qualidade
      74 testes
      Backup diário
      Conflito de edição
```

---

## ⏱️ Impacto: antes × depois

| Tarefa | ⏳ Antes | ⚡ Depois | 📉 Ganho |
|---|---|---|---|
| Montar e analisar um orçamento | Planilha com dezenas de buscas encadeadas; as análises exigiam muito esforço e podiam levar **horas** | **Segundos**, numa regra única e testada | ⚡ De horas para segundos |
| Leque de análises possíveis | Limitado pela dificuldade de montar cada análise | Muito maior: margem por cliente, escolha de lote, custo, ICMS, frete e prazo | 🔍 Mais oportunidades de análise |

> Tempos em **médias estimadas** por tarefa.

---

## 📊 Em números

| Indicador | Valor |
|---|---|
| Testes automáticos | **74** (regras, banco, leitura de planilhas, janela e capa) |
| Código do programa | ~**1.700** linhas em 25 arquivos Python |
| Código de teste | ~**650** linhas |
| Leitura do estoque (≈2.500 linhas) | **0,5 s** |
| Camadas | 3 (interface → regras → dados) |
| Backup | 1 cópia por dia, guarda as últimas 14 |

---

## 📸 Telas

> Todas as fotos usam **dados fictícios** (clientes, lotes e preços inventados), sem logo e sem nome de empresa.

![Orçamento em modo escuro](docs/telas/01_orcamento_escuro.png)
*Tela principal: preço calculado antes da negociação, desconto equivalente em cada linha e aviso amarelo quando passa do limite.*

| | |
|:--:|:--:|
| ![Modo claro](docs/telas/02_orcamento_claro.png) | ![Avisos de lote](docs/telas/03_lote_repetido_e_avisos.png) |
| *Modo claro, escolhido por pessoa* | *Lote repetido pede a largura; lote inexistente é apontado* |
| ![Margem do cliente](docs/telas/04_margem_do_cliente.png) | ![Orçamentos salvos](docs/telas/05_orcamentos_salvos.png) |
| *Margem do cliente editável, com a margem de negociação calculada* | *Orçamentos salvos, busca e Lixeira com restauração* |

![Capa em PDF](docs/telas/06_capa_em_pdf.png)
*Capa em PDF (A4 horizontal): nunca mostra custo, margem nem piso.*

---

## ✨ Funcionalidades

- 📦 **Estoque do ERP** lido direto da planilha exportada, ignorando a linha de índices do fim.
- 🔎 **Lote repetido resolvido por regra**: largura digitada, depois a menor linha que cobre o pedido; sem largura, a pessoa escolhe clicando na linha.
- 👤 **Margem por cliente** importada da tabela de margens (margem realizada ponderada por kg) e **editável na tela**, com versão, autor e data. Reimportar não sobrescreve o que foi ajustado à mão.
- 💲 **Preço em tempo real**: custo, piso e preço inicial por kg, mudando junto com o **frete** (por região) e a **condição de pagamento**.
- 🤝 **Negociação**: o vendedor digita o preço; o programa mostra margem real e desconto equivalente.
- 🟡 **Aviso de desconto acima do limite**: segue, mas exige o campo "Aprovado por" para gerar o PDF.
- 🧾 **Número do orçamento** por ano (`001/26`), cada item guarda uma **foto do estoque** do momento em que foi salvo.
- 📄 **Capa em PDF** pronta para enviar ao cliente.
- 🗑️ **Lixeira**: excluir manda para a Lixeira, de onde se restaura.
- 🌗 **Modo claro e escuro**, escolhido por usuário do Windows.
- 💾 **Backup diário** automático do banco.
- ✔ **Retorno do SALVAR** ao lado do botão: ícone girando enquanto grava, ✔ verde ou ✖ vermelho com o motivo.

---

## 🧮 Como o preço é calculado

```mermaid
flowchart LR
    A[Preço do estoque] -->|× fator do ICMS de entrada| B[Custo]
    B -->|× 1 + margem do cliente| C[Base]
    C -->|+ frete R$/kg| D[Base + frete]
    D -->|× fator da condição de pagamento| E[Piso bruto]
    E -->|× 1 + margem de negociação| F[Preço inicial]
    F -->|vendedor digita o preço| G[Preço negociado]
    G --> H{Desconto ≤ margem<br/>de negociação?}
    H -->|sim| I[✅ segue]
    H -->|não| J[🟡 aviso + aprovação]
```

| Etapa | Regra |
|---|---|
| **Custo** | preço unitário × fator do ICMS (0% → 1,0; acima de 0 → `(1 − ICMS) × (1 − PIS/COFINS)`), para qualquer alíquota |
| **Margem de negociação** | 10% da margem do cliente (valor absoluto, para margem negativa também haver folga) |
| **Piso** | preço inicial − base × margem de negociação (desconto máximo) |
| **Desconto equivalente** | (preço inicial − negociado) ÷ base |
| **Fora do cálculo** | ICMS no preço de venda, IPI e serviço (ficam só como informação na capa) |

---

## 🏗️ Arquitetura

```mermaid
flowchart TB
    subgraph Interface["🖥️ Interface (PySide6)"]
        J[Janela principal]
        D[Diálogos: margem, abrir, Lixeira]
        C[Capa em PDF]
    end
    subgraph Regras["⚙️ Regras (sem tela)"]
        P[Preço]
        L[Lote repetido]
        O[Linhas do orçamento]
    end
    subgraph Dados["🗄️ Dados"]
        E[Leitor do estoque]
        M[Leitor de margens]
        R[(Repositórios SQLite)]
        B[Backup diário]
    end
    Interface --> Regras --> Dados
```

A regra de negócio não conhece a tela, e a tela não conhece o banco: cada camada pode ser testada e trocada sozinha.

| Tecnologia | Aplicação no projeto |
|---|---|
| **Python 3.12** | Linguagem do programa |
| **PySide6 (Qt)** | Interface desktop, tabela editável, modo claro/escuro, geração do PDF |
| **SQLite** | Margens e orçamentos, em modo de diário tradicional (compatível com pasta de rede) |
| **openpyxl** | Leitura das planilhas de estoque e de margens |
| **pytest** | 74 testes, incluindo a janela em modo offscreen |
| **Ruff** | Padronização e verificação do código |
| **PyInstaller** | Empacotamento em `.exe` (próxima etapa) |

---

## 🗃️ Modelo de dados

```mermaid
erDiagram
    MARGEM_CLIENTE {
        text cliente
        real margem
        text origem
        int versao
        text alterado_por
        text alterado_em
    }
    ORCAMENTO ||--|{ ITEM : contem
    ORCAMENTO {
        int ano
        int seq
        text numero
        text cliente
        text estado
        int versao
    }
    ITEM {
        text lote
        real kg
        real negociado
        real custo
        real piso
        real espessura
        real largura
        text acabamento
    }
```

- **Versão em cada registro**: ao salvar uma versão que já não é a atual, o programa pergunta se mostra o que foi salvo, se salva por cima ou se volta.
- **Exclusão lógica**: nada é apagado de imediato; vai para a Lixeira.
- Banco atrás de uma classe repositório, para poder ser trocado no futuro.

---

## 🛠️ Como foi desenvolvido

- Regras de negócio escritas **primeiro como testes**, usando os números da planilha de origem como conferência.
- Camadas independentes e interface testada sem abrir janela.
- Evolução em etapas pequenas, com commits descritivos.
- Visual próprio ("Cinza"): barra lateral, fonte Trebuchet MS, cinza escuro e cinza claro nos modos escuro e claro.

### 🗺️ Roteiro

- [x] Projeto criado (pasta, ambiente, Git)
- [x] Leitor do estoque e regra do lote repetido
- [x] Margens por cliente (importação e edição com versão)
- [x] Cálculo de preço, com frete, prazo e margem de negociação
- [x] Tela principal, salvar com número, abrir, Lixeira, capa em PDF e backup diário
- [x] Retorno do SALVAR com ícone
- [ ] Empacotar em `.exe`
- [ ] Ajustes finos da capa
- [ ] Serviço e tabela de quantidade no preço (se vierem a ser necessários)

---

## 🧠 Competências demonstradas

Python moderno · interface desktop com Qt · modelagem de regras de negócio · testes automatizados · SQLite com controle de versão e conflito · geração de PDF · leitura de planilhas · arquitetura em camadas · design de interface com tema claro e escuro.

<div align="center">

**Do estoque ao orçamento em segundos, com o preço sempre dentro do limite combinado.**

</div>
