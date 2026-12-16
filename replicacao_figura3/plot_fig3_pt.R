# Figura 3 de Imberg et al. (2025) replicada no TCC, com rótulos em português.
# Uso: Rscript plot_fig3_pt.R <arquivo.rds> <saida.png>
suppressMessages(library(tidyverse))
args <- commandArgs(trailingOnly = TRUE)
a <- readRDS(args[1])
a$r2lab <- factor(a$r2, labels = c("R^2 == '0,10'", "R^2 == '0,50'", "R^2 == '0,75'", "R^2 == '0,90'"))
a$siglab <- factor(a$bandwidth, labels = c("b == '0,1'", "b == 1", "b == 10"))  # b = largura de banda do núcleo
breaks <- c("const", "cv", "ratio", "pps", "lm", "gam")
labels <- c("AAS", "Variável de controle", "Estimador razão", "Importância (PPT em z)",
            "Ativa + regressão linear", "Ativa + GAM")
a <- a %>% mutate(mnum = as.numeric(factor(model, levels = breaks)),
                  ystar = max(rmse) - 0.3 * 1.2^(-2.5 * mnum))
p <- ggplot(a, aes(n, colour = model, fill = model, linetype = model)) +
  geom_ribbon(aes(ymin = rmse_low, ymax = rmse_high), colour = NA, alpha = 0.4, show.legend = FALSE) +
  geom_line(aes(y = rmse), linewidth = 0.8) +
  geom_text(aes(y = ystar, label = star), size = 5, vjust = 1, show.legend = FALSE) +
  scale_colour_brewer(palette = "Dark2", breaks = breaks, labels = labels) +
  scale_fill_brewer(palette = "Dark2", breaks = breaks, labels = labels) +
  scale_linetype_discrete(breaks = breaks, labels = labels) +
  scale_y_log10(labels = scales::label_number(decimal.mark = ",", drop0trailing = TRUE)) +
  scale_x_continuous(labels = scales::label_number(decimal.mark = ",")) +
  facet_grid(r2lab ~ siglab, labeller = label_parsed) +
  labs(x = "Tamanho da amostra (n)", y = "eRMSE (escala log)", colour = NULL, fill = NULL, linetype = NULL) +
  theme_bw(base_size = 10) +
  theme(legend.position = "bottom", panel.grid = element_blank(), strip.background = element_blank(),
        legend.key.width = unit(1.1, "cm")) +
  guides(colour = guide_legend(nrow = 2), linetype = guide_legend(nrow = 2))
ggsave(args[2], p, width = 160, height = 150, units = "mm", dpi = 300)
