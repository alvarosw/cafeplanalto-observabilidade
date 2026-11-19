-- Esquema e cafes de exemplo da loja Cafe Planalto.
CREATE EXTENSION IF NOT EXISTS pg_stat_statements;

CREATE TABLE produtos (
    id           serial PRIMARY KEY,
    nome         text NOT NULL,
    descricao    text,
    preco_reais  numeric(10,2) NOT NULL CHECK (preco_reais >= 0)
);

CREATE TABLE pedidos (
    id           bigserial PRIMARY KEY,
    produto_id   integer NOT NULL REFERENCES produtos(id),
    quantidade   integer NOT NULL CHECK (quantidade > 0),
    valor_reais  numeric(10,2) NOT NULL,
    criado_em    timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX pedidos_criado_em_idx ON pedidos (criado_em);

INSERT INTO produtos (nome, descricao, preco_reais) VALUES
  ('Arabica do Planalto Torra Media', 'Graos das serras do Planalto da Conquista. Notas de caramelo e castanha.', 34.90),
  ('Catuai Vermelho Safra Serrana', 'Corpo equilibrado, acidez citrica suave. Torra media-clara.', 38.50),
  ('Bourbon Amarelo Cerrado Baiano', 'Doce, com notas de mel e frutas amarelas. Cafe de altitude.', 42.00),
  ('Blend Conquista Chocolate', 'Blend para o dia a dia, com amargor leve e final de chocolate ao leite.', 31.90),
  ('Natural do Sertao Verde', 'Processo natural, notas de frutas vermelhas. Edicao limitada.', 45.00),
  ('Descafeinado Planalto Suave', 'Descafeinado por processo suico, sabor limpo e redondo.', 29.90),
  ('Cold Brew do Planalto 300 ml', 'Extracao a frio por 18 horas, pronto para servir gelado.', 16.90),
  ('Torra Escura Vitoria 500 g', 'Torra escura para espresso, encorpado e intenso.', 49.90);
