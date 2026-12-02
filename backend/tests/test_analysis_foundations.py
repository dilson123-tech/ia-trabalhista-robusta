from app.services.analysis_foundations import build_analysis_foundations


def test_trabalhista_fgts_foundations_do_not_leak_civil_environmental_facts():
    case = {
        "case_number": "PILOTO-TRAB-005",
        "title": "FGTS não recolhido — ausência de depósitos durante o contrato",
        "description": """
        Parte reclamante: Roberto Almeida Santos.
        Parte reclamada: Construções Atlântico LTDA.
        Área jurídica: Trabalhista.
        O reclamante relata ausência de depósitos mensais de FGTS,
        depósitos parciais, extrato analítico do FGTS, conta vinculada,
        GFIP, SEFIP e eSocial.
        """,
        "legal_area": "trabalhista",
    }
    technical = {
        "summary": "Caso trabalhista sobre FGTS não recolhido e necessidade de cálculo.",
        "issues": ["Necessidade de extrato analítico completo do FGTS."],
        "next_steps": ["Conferir holerites e comprovantes de recolhimento."],
    }

    payload = build_analysis_foundations(case, technical, {}, {})
    elements = payload["factual_elements_considered"]
    joined = " ".join(elements).lower()

    assert "poeira" not in joined
    assert "cimento" not in joined
    assert any("fgts" in item.lower() for item in elements)


def test_civil_ambiental_foundations_keep_environmental_facts_when_area_matches():
    case = {
        "case_number": "PILOTO-CIV-001",
        "title": "Poeira de cimento em imóvel vizinho",
        "description": """
        Área jurídica: Civil ambiental.
        Relato de poeira de cimento, ruído e material particulado vindos do imóvel vizinho.
        """,
        "legal_area": "civil_ambiental",
    }
    technical = {
        "summary": "Caso civil ambiental sobre poeira de cimento e ruído.",
        "issues": [],
        "next_steps": [],
    }

    payload = build_analysis_foundations(case, technical, {}, {})
    elements = payload["factual_elements_considered"]
    joined = " ".join(elements).lower()

    assert "poeira" in joined
    assert "cimento" in joined


def test_criminal_foundations_include_criminal_basis_and_no_labor_leak():
    case = {
        "case_number": "CRIM-001",
        "title": "Prisão em flagrante e pedido de liberdade provisória",
        "description": """
        Área jurídica: Criminal.
        Relato de prisão em flagrante, audiência de custódia,
        liberdade provisória, medidas cautelares e testemunha conhecida.
        """,
        "legal_area": "criminal",
    }
    technical = {
        "summary": "Caso criminal sobre prisão em flagrante e liberdade provisória.",
        "issues": ["Necessidade de conferir auto de prisão em flagrante e decisão de custódia."],
        "next_steps": ["Avaliar liberdade provisória e medidas cautelares diversas da prisão."],
        "legal_area": "criminal",
    }

    payload = build_analysis_foundations(case, technical, {}, {})
    basis = " ".join(payload["normative_basis"]).lower()
    elements = " ".join(payload["factual_elements_considered"]).lower()
    disclaimer = payload["disclaimer"].lower()

    assert "código de processo penal" in basis
    assert "prisão" in basis or "prisao" in basis
    assert "flagrante" in elements
    assert "liberdade provisória" in elements or "liberdade provisoria" in elements
    assert "fgts" not in elements
    assert "clt" not in basis
    assert "advogado" in disclaimer
    assert "promessa de resultado" in disclaimer


def _gaps(area, issues, next_steps=()):
    case = {"legal_area": area, "description": "Caso de teste."}
    technical = {"summary": "Teste.", "issues": list(issues), "next_steps": list(next_steps)}
    return build_analysis_foundations(case, technical, {}, {})["probative_gaps"]


_NO_GAPS = ["Não há lacunas probatórias relevantes explicitadas no estado atual da análise."]


# --- B2: preservação individual das pendências, deduplicação, ordem e limite ---


def test_probative_gaps_empty_keeps_default_message():
    assert _gaps("trabalhista", []) == _NO_GAPS


def test_probative_gaps_legitimate_pending_without_rule_is_preserved():
    gaps = _gaps("trabalhista", ["Juntar fotos do local.", "Juntar termo de rescisão assinado."])
    assert gaps == [
        "Necessidade de prova visual datada (fotos/vídeos) para reforçar materialidade dos fatos.",
        "Juntar termo de rescisão assinado.",
    ]

    assert _gaps("civel", ["Conferir dados cadastrais atualizados."]) == ["Conferir dados cadastrais atualizados."]


def test_probative_gaps_rule_label_does_not_drop_other_legitimate_pendings():
    gaps = _gaps("trabalhista", ["Juntar controle de ponto do período.", "Juntar fotos do local."])
    assert gaps == [
        "Juntar controle de ponto do período.",
        "Necessidade de prova visual datada (fotos/vídeos) para reforçar materialidade dos fatos.",
    ]

    reversed_gaps = _gaps("trabalhista", ["Juntar fotos do local.", "Juntar controle de ponto do período."])
    assert reversed_gaps == [
        "Necessidade de prova visual datada (fotos/vídeos) para reforçar materialidade dos fatos.",
        "Juntar controle de ponto do período.",
    ]


def test_probative_gaps_next_steps_feed_rules_but_are_not_copied():
    gaps = _gaps(
        "trabalhista",
        ["Juntar controle de ponto do período."],
        ["Juntar fotos do local.", "Reunir holerites."],
    )
    assert gaps == [
        "Juntar controle de ponto do período.",
        "Necessidade de prova visual datada (fotos/vídeos) para reforçar materialidade dos fatos.",
    ]


def test_probative_gaps_deduplicate_labels_and_pendings():
    gaps = _gaps(
        "trabalhista",
        ["Juntar termo de rescisão.", "juntar  termo de rescisão", "Juntar fotos do local.", "Anexar vídeo da portaria."],
    )
    assert gaps == [
        "Juntar termo de rescisão.",
        "Necessidade de prova visual datada (fotos/vídeos) para reforçar materialidade dos fatos.",
    ]


def test_probative_gaps_respect_six_item_limit_in_deterministic_order():
    pending = [f"Juntar documento complementar {n}." for n in range(1, 9)]
    assert _gaps("trabalhista", pending) == pending[:6]

    mixed = _gaps(
        "civil_ambiental",
        [
            "Juntar fotos da obra.",
            "Juntar escritura do imóvel.",
            "Medição acústica e poeira.",
            "Arrolar testemunhas.",
            "Juntar notificação enviada.",
            "Juntar matrícula atualizada.",
            "Juntar perícia anterior.",
        ],
    )
    assert len(mixed) == 6
    assert mixed == [
        "Necessidade de prova visual datada (fotos/vídeos) para reforçar materialidade dos fatos.",
        "Juntar escritura do imóvel.",
        "Necessidade de prova ou medição acústica do ruído alegado.",
        "Necessidade de prova técnica ambiental sobre poeira/material particulado.",
        "Necessidade de qualificar testemunhas e organizar a pertinência da prova oral.",
        "Necessidade de comprovar documentalmente a notificação extrajudicial e seu recebimento.",
    ]


# --- Comportamento criminal do baseline preservado na área criminal ---


def test_probative_gaps_criminal_keeps_criminal_recommendations():
    gaps = " ".join(
        _gaps("criminal", ["Prisão em flagrante e pedido de liberdade provisória."], ["Analisar denúncia."])
    ).lower()

    assert "nota de culpa" in gaps
    assert "liberdade provisória" in gaps
    assert "denúncia" in gaps


def test_probative_gaps_criminal_area_preserves_uncovered_pending():
    assert _gaps("criminal", ["Juntar folha de antecedentes."]) == ["Juntar folha de antecedentes."]


# --- B3: finalidade médica previdenciária ---


def test_probative_gaps_medical_differs_by_area():
    # "laudo médico" isolado não demonstra finalidade de incapacidade/deficiência;
    # a pendência original é preservada. A recomendação especializada exige finalidade explícita.
    assert _gaps("previdenciario", ["Necessário laudo médico."]) == ["Necessário laudo médico."]
    previd = " ".join(_gaps("previdenciario", ["Necessário laudo médico da incapacidade."])).lower()
    assert "incapacidade ou deficiência" in previd
    assert "nexo causal" not in previd

    civil = " ".join(_gaps("civil_ambiental", ["Laudo médico atualizado."])).lower()
    assert "nexo causal" in civil


def test_probative_gaps_previdenciario_non_medical_laudo_does_not_trigger_medical_rules():
    gaps = _gaps("previdenciario", ["Juntar laudo contábil."])
    assert gaps == ["Juntar laudo contábil."]


def test_probative_gaps_bpc_idoso_without_medical_purpose_has_no_medical_recommendation():
    gaps = " ".join(_gaps("previdenciario", ["BPC para idoso: juntar CadÚnico e comprovante de renda."])).lower()
    assert "incapacidade" not in gaps
    assert "deficiência" not in gaps
    assert "laudo" not in gaps
