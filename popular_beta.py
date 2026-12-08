"""Popula o banco BETA (SQLite local) com moradores FICTÍCIOS para testes.

Uso (pelo popular_beta.bat): só roda em modo BETA com SQLite; nunca toca o Supabase.
Cada execução ADICIONA mais unidades fictícias (as existentes nunca são alteradas).
"""
import os
import random
import sys

if not os.getenv("PORTARIA_BETA"):
    sys.exit("Recusado: defina PORTARIA_BETA=1 (use popular_beta.bat). Este script é só para o banco BETA.")

from datetime import timedelta

from app import config  # noqa: E402  (levanta erro se não for SQLite)
from app.database import Base, SessionLocal, engine, garantir_colunas  # noqa: E402
from app.models import PARENTESCOS, Pessoa, Recebimento, Registro, Unidade, Veiculo  # noqa: E402

if not config.DATABASE_URL.startswith("sqlite"):
    sys.exit("Recusado: banco não é SQLite.")

random.seed(2026)
NOMES = ["Ana", "Bruno", "Carla", "Diego", "Elaine", "Fábio", "Gabriela", "Hugo", "Isabela", "João", "Karina",
         "Lucas", "Mariana", "Nelson", "Olívia", "Paulo", "Queila", "Rafael", "Sandra", "Tiago", "Úrsula",
         "Vinícius", "Wanda", "Xavier", "Yara", "Zeca", "Beatriz", "Caio", "Débora", "Eduardo"]
SOBRENOMES = ["Silva", "Souza", "Oliveira", "Santos", "Lima", "Pereira", "Costa", "Ferreira", "Almeida", "Ribeiro",
              "Carvalho", "Gomes", "Martins", "Rocha", "Barbosa", "Araújo", "Moreira", "Nunes", "Teixeira", "Dias"]
VEICULOS = [("Gol", "Prata"), ("Onix", "Branco"), ("HB20", "Preto"), ("Civic", "Cinza"), ("Corolla", "Branco"),
            ("Palio", "Vermelho"), ("Fiesta", "Azul"), ("Uno", "Branco"), ("Kwid", "Laranja"), ("Argo", "Cinza")]
APTOS = [f"{andar}0{num}" for andar in range(1, 5) for num in range(1, 5)]
_seq = {"tel": 0, "cpf": 0}


def nome():
    return f"{random.choice(NOMES)} {random.choice(SOBRENOMES)} {random.choice(SOBRENOMES)}".upper()


def tel():
    _seq["tel"] += 1
    return f"(11) 90000-{_seq['tel']:04d}"  # faixa fictícia


def cpf():
    _seq["cpf"] += 1
    n = f"{_seq['cpf']:06d}"
    return f"000.{n[:3]}.{n[3:]}-00"  # claramente fictício


def placa():
    return f"{''.join(random.choices('ABCDEFGHJKLMNPRSTUVWXYZ', k=3))}{random.randint(1, 9)}{random.choice('ABCDEFGH')}{random.randint(10, 99)}"


Base.metadata.create_all(engine)
garantir_colunas()
db = SessionLocal()
existentes = {b for (b,) in db.query(Unidade.bloco_apto).all()}
criadas = 0
for bloco in range(1, 16):
    for apto in random.sample(APTOS, k=random.randint(4, 8)):
        chave = f"{bloco:02d}/{apto}"
        if chave in existentes:
            continue
        prop = nome()
        u = Unidade(bloco_apto=chave, ativo=random.random() > 0.05, proprietario=prop, cpf=cpf(), telefone=tel(),
                    email=f"{prop.split()[0].lower()}{bloco}{apto}@exemplo.com", observacoes="[FICTÍCIO] dado de teste",
                    interfonar_1=prop.split()[0].title())
        if random.random() < 0.35:   # alugado
            inq = nome()
            u.inquilino, u.inquilino_nome, u.inquilino_cpf, u.inquilino_telefone = True, inq, cpf(), tel()
            u.inquilino_email = f"{inq.split()[0].lower()}@exemplo.com"
        responsavel = u.inquilino_nome if u.inquilino else prop
        sobrenome = responsavel.split()[-1]
        for i in range(random.randint(0, 3)):
            u.pessoas.append(Pessoa(tipo="MORADOR", nome=f"{random.choice(NOMES)} {sobrenome}".upper(), cpf=cpf(),
                                    telefone=tel() if random.random() < 0.7 else "",
                                    parentesco=random.choice(PARENTESCOS), liberacao="LIBERADO"))
        for i in range(random.randint(0, 2)):
            u.pessoas.append(Pessoa(tipo="AUTORIZADO", nome=nome(), cpf=cpf(), telefone=tel(),
                                    parentesco=random.choice(["AMIGO(A)", "TIO(A)", "PRIMO(A)"]),
                                    liberacao=random.choice(["LIBERADO", "LIBERADO", "NÃO LIBERADO"])))
        if random.random() < 0.25:
            u.pessoas.append(Pessoa(tipo="DIARISTA", nome=nome(), cpf=cpf(), telefone=tel(), liberacao="LIBERADO"))
        for i in range(random.randint(0, 2)):
            modelo, cor = random.choice(VEICULOS)
            u.veiculos.append(Veiculo(modelo=modelo, cor=cor, placa=placa()))
        db.add(u)
        criadas += 1
db.commit()
print(f"Banco beta: {criadas} unidades fictícias criadas ({db.query(Unidade).count()} no total).")

# Popula encomendas de teste com códigos de barras de 1 a 4 dígitos (sem duplicar códigos existentes)
ENCOMENDAS_TESTE = [
    # (codigo, origem, descricao, entregador, volumes, dias_atras, avisado, ja_retirado)
    ("5", "Shopee", "Capinha de celular", "Correios", 1, 0, False, False),
    ("9", "Mercado Livre", "Fone Bluetooth", "Envios Extra", 1, 1, True, False),
    ("12", "Amazon", "Livros (2 unid.)", "Total Express", 1, 0, False, False),
    ("45", "Farmácia", "Medicamentos", "Motoboy", 1, 0, True, False),
    ("88", "Shein", "Pacote de roupas", "Anjun Express", 2, 2, False, False),
    ("105", "Mercado Livre", "Tênis esportivo", "Mercado Envios", 1, 1, True, False),
    ("230", "Magazine Luiza", "Cafeteira elétrica", "Magalu Entregas", 1, 3, False, False),
    ("507", "AliExpress", "Teclado mecânico", "Correios", 1, 5, True, False),
    ("890", "Correios", "Envelope registrado", "Correios", 1, 8, True, False),
    ("0007", "Amazon", "Caixa média", "Loggi", 1, 0, False, False),
    ("0042", "Shopee", "Kit cozinha", "J&T Express", 2, 2, False, False),
    ("1001", "Mercado Livre", "Monitor 24 pol.", "Mercado Envios", 1, 0, True, False),
    ("1024", "Amazon", "Suplementos", "Jadlog", 3, 4, False, False),
    ("2050", "Shein", "Bolsa feminina", "Correios", 1, 9, True, False),
    ("3310", "Magazine Luiza", "Fritadeira Air Fryer", "Transportadora", 1, 1, False, False),
    ("4820", "iFood / Delivery", "Cesta café da manhã", "Motoboy", 1, 0, True, False),
    ("7700", "Shopee", "Luminária de mesa", "Sequóia", 1, 11, False, False),
    ("0099", "Mercado Livre", "Mouse sem fio", "Mercado Envios", 1, 2, True, True),
]

unidades_ativas = db.query(Unidade).filter(Unidade.ativo.is_(True)).order_by(Unidade.bloco_apto).all()
codigos_existentes = {c for (c,) in db.query(Recebimento.codigo_barras).all() if c}
agora_ref = config.agora()
rec_criados = 0
for idx, (cod, orig, desc, entr, vols, dias, avisado, retirado) in enumerate(ENCOMENDAS_TESTE):
    if cod in codigos_existentes or not unidades_ativas:
        continue
    u = unidades_ativas[(idx * 7) % len(unidades_ativas)]
    dest = u.inquilino_nome if (u.inquilino and u.inquilino_nome) else u.proprietario
    fone = (u.inquilino_telefone if u.inquilino else u.telefone) or u.telefone
    dt_rec = agora_ref - timedelta(days=dias, hours=(idx % 6) + 1)
    r = Recebimento(
        recebida_em=dt_rec,
        codigo_barras=cod,
        origem=orig,
        descricao=desc,
        volumes=vols,
        bloco_apto=u.bloco_apto,
        destinatario=dest,
        telefone=fone,
        observacoes="[TESTE] Código curto para validar leitura/busca" if dias >= 8 else "",
        entregador=entr,
        recebido_por="Administrador",
        avisado_em=(dt_rec + timedelta(minutes=15)) if avisado else None,
        retirada_em=(dt_rec + timedelta(hours=3)) if retirado else None,
        retirado_por=dest if retirado else "",
        entregue_por="Administrador" if retirado else "",
    )
    db.add(r)
    rec_criados += 1

db.commit()
print(f"Banco beta: {rec_criados} encomendas de teste criadas ({db.query(Recebimento).count()} no total).")

# Popula registros de acesso: visitantes/prestadores ainda dentro (sem saída) + histórico já finalizado
EMPRESAS_PRESTADOR = ["Vivo Fibra", "Claro / NET", "Eletrotécnica Luz", "Hidráulica Rápida", "Ar-Condicionado Clima",
                      "Chaveiro 24h", "Dedetizadora Limpa", "Marcenaria Arte", "Vidraçaria Cristal"]
cpfs_reg_existentes = {c for (c,) in db.query(Registro.cpf).all() if c}
reg_abertos_criados = 0
reg_fechados_criados = 0

# 1) 7 acessos em aberto (precisam registrar saída — aparecem em "Dentro do condomínio agora")
ABERTOS_SPEC = [
    ("VISITANTE", "", True, 35),
    ("PRESTADOR", "Vivo Fibra", True, 55),
    ("VISITANTE", "", False, 80),
    ("PRESTADOR", "Hidráulica Rápida", True, 115),
    ("VISITANTE", "", True, 150),
    ("PRESTADOR", "Ar-Condicionado Clima", False, 195),
    ("VISITANTE", "", False, 240),
]
for idx, (tipo, emp, com_carro, mins_atras) in enumerate(ABERTOS_SPEC, start=1):
    doc = f"000.900.{idx:03d}-00"
    if doc in cpfs_reg_existentes or not unidades_ativas:
        continue
    u = unidades_ativas[(idx * 5) % len(unidades_ativas)]
    mod, cor = random.choice(VEICULOS)
    dt_ent = agora_ref - timedelta(minutes=mins_atras)
    db.add(Registro(
        tipo=tipo,
        entrada=dt_ent,
        saida=None,
        bloco_apto=u.bloco_apto,
        nome=nome(),
        cpf=doc,
        telefone=tel() if idx % 2 == 0 else "",
        empresa=emp,
        veiculo=f"{mod} {cor}" if com_carro else "",
        placa=placa() if com_carro else "",
        autorizado_por="Administrador",
        registrado_por="admin",
        observacoes="[TESTE] Aguardando saída" if tipo == "PRESTADOR" else "",
    ))
    reg_abertos_criados += 1

# 2) 38 acessos já finalizados (alguns de hoje + últimos 10 dias, para testar Painel e paginação de 30/página)
for idx in range(1, 39):
    doc = f"000.910.{idx:03d}-00"
    if doc in cpfs_reg_existentes or not unidades_ativas:
        continue
    u = unidades_ativas[(idx * 3 + 2) % len(unidades_ativas)]
    eh_prest = (idx % 3 == 0)
    tipo = "PRESTADOR" if eh_prest else "VISITANTE"
    emp = EMPRESAS_PRESTADOR[idx % len(EMPRESAS_PRESTADOR)] if eh_prest else ""
    com_carro = (idx % 2 == 0)
    mod, cor = random.choice(VEICULOS)
    if idx <= 8:  # acessos de hoje já concluídos
        dt_ent = agora_ref - timedelta(minutes=40 + idx * 25)
        duracao = timedelta(minutes=20 + (idx % 4) * 15)
    else:  # dias anteriores
        dt_ent = agora_ref - timedelta(days=(idx - 6) // 3 + 1, hours=idx % 8)
        duracao = timedelta(minutes=35 + (idx % 5) * 25)
    db.add(Registro(
        tipo=tipo,
        entrada=dt_ent,
        saida=dt_ent + duracao,
        bloco_apto=u.bloco_apto,
        nome=nome(),
        cpf=doc,
        telefone=tel() if idx % 3 != 0 else "",
        empresa=emp,
        veiculo=f"{mod} {cor}" if com_carro else "",
        placa=placa() if com_carro else "",
        autorizado_por="Administrador",
        registrado_por="admin",
        observacoes="",
    ))
    reg_fechados_criados += 1

db.commit()
print(f"Banco beta: {reg_abertos_criados} acessos em aberto + {reg_fechados_criados} finalizados criados ({db.query(Registro).count()} no total).")
db.close()
