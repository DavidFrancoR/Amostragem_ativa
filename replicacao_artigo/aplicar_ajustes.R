# Aplica ao código de imbhe/ActiveSampling os ajustes usados na replicação.
# Rode de dentro da pasta ActiveSampling-main:  Rscript ../replicacao_artigo/aplicar_ajustes.R
# Nenhum ajuste muda os métodos; servem só para o código rodar (Linux e pacotes).

trocar <- function(arquivo, de, para) {
  x <- readLines(arquivo, warn = FALSE)
  if (!any(grepl(de, x, fixed = TRUE))) {
    message("já ajustado ou não encontrado: ", arquivo)
    return(invisible(FALSE))
  }
  writeLines(sub(de, para, x, fixed = TRUE), arquivo)
  message("ajustado: ", arquivo)
  invisible(TRUE)
}

# 1. Nome do arquivo de dados (Linux diferencia maiúsculas de minúsculas).
trocar("Application/Rscript/Figure 1.R",
       'load("Application/Data/data.R")', 'load("Application/Data/Data.R")')

# 2. Nome da pasta de scripts.
trocar("Application/Rscript/test_active_sampling.R",
       'source("Application/RScript/active_sampling.R")',
       'source("Application/Rscript/active_sampling.R")')

# 3. Pacote ragg (usado para salvar as figuras suplementares).
trocar("Simulation experiments/Rscript/supplemental_experiments.R",
       '"TeachingDemos", "tidyverse"))', '"TeachingDemos", "tidyverse", "ragg"))')
