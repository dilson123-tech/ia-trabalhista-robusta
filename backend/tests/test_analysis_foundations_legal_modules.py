from app.services.analysis_foundations import build_analysis_foundations


def test_consumer_foundations_use_consumer_basis_from_generic_civel():
    foundations = build_analysis_foundations(
        case={
            "legal_area": "civel",
            "action_type": "Consumidor — vício do produto",
            "description": "Consumidor comprou produto com defeito e tem protocolo contra fornecedor.",
        },
        technical={
            "legal_area": "consumidor",
            "summary": "Caso consumerista com produto com defeito.",
            "issues": ["Produto com defeito e protocolos pendentes."],
            "next_steps": ["Anexar nota fiscal e protocolos."],
        },
        viability={"label": "Viabilidade moderada"},
        decision={"final_status": "MODERADA"},
    )

    assert foundations["analysis_context"]["legal_area"] == "consumidor"
    assert any("Código de Defesa do Consumidor" in item for item in foundations["normative_basis"])
    assert any("produto" in item.lower() or "fornecedor" in item.lower() for item in foundations["factual_elements_considered"])


def test_family_foundations_use_sensitive_family_disclaimer():
    foundations = build_analysis_foundations(
        case={
            "legal_area": "civel",
            "action_type": "Família — guarda",
            "description": "Caso de guarda de menor e convivência familiar.",
        },
        technical={
            "summary": "Caso de família com guarda e menor.",
            "issues": ["Guarda e convivência precisam de prova."],
            "next_steps": ["Anexar certidão e documentos familiares."],
        },
        viability={"label": "Viabilidade moderada"},
        decision={"final_status": "MODERADA"},
    )

    assert foundations["analysis_context"]["legal_area"] == "familia"
    assert any("Código Civil" in item for item in foundations["normative_basis"])
    assert "dados sensíveis" in foundations["disclaimer"]


def test_previdenciario_foundations_use_bpc_loas_basis():
    foundations = build_analysis_foundations(
        case={
            "legal_area": "civel",
            "action_type": "BPC/LOAS",
            "description": "Pedido de BPC/LOAS para idoso com CadÚnico, renda familiar e indeferimento do INSS.",
        },
        technical={
            "summary": "Caso de BPC/LOAS com vulnerabilidade social.",
            "issues": ["Necessário CadÚnico, renda e laudo."],
            "next_steps": ["Anexar decisão do INSS e documentos sociais."],
        },
        viability={"label": "Viabilidade moderada"},
        decision={"final_status": "MODERADA"},
    )

    assert foundations["analysis_context"]["legal_area"] == "previdenciario"
    assert any("Lei 8.742/1993" in item for item in foundations["normative_basis"])
    assert "previdenciária/assistencial" in foundations["disclaimer"]


# --- B3: finalidade médica previdenciária ---

_INCAPACITY_LABEL = (
    "Necessidade de laudo/relatório médico para comprovar, se invocado, o requisito de incapacidade ou deficiência."
)


def _previd_gaps(issues, description="BPC/LOAS."):
    foundations = build_analysis_foundations(
        case={"legal_area": "previdenciario", "description": description},
        technical={"summary": "BPC.", "issues": list(issues), "next_steps": []},
        viability={},
        decision={},
    )
    return foundations["probative_gaps"]


def test_previdenciario_probative_gaps_medical_without_causal_nexus():
    foundations = build_analysis_foundations(
        case={"legal_area": "previdenciario", "description": "BPC/LOAS para idoso."},
        technical={
            "summary": "BPC.",
            "issues": ["Necessário laudo médico e CadÚnico."],
            "next_steps": ["Agendar avaliação social."],
        },
        viability={},
        decision={},
    )
    # "laudo médico" sem finalidade de incapacidade/deficiência não gera a
    # recomendação especializada (BPC ao idoso); a pendência original é preservada.
    assert foundations["probative_gaps"] == ["Necessário laudo médico e CadÚnico."]
    gaps = " ".join(foundations["probative_gaps"]).lower()

    assert "incapacidade" not in gaps
    assert "nexo causal" not in gaps


def test_previdenciario_bpc_idoso_laudo_alone_has_no_medical_recommendation():
    gaps = " ".join(_previd_gaps(["Necessário CadÚnico, renda e laudo."], description="BPC/LOAS para idoso.")).lower()

    assert "incapacidade" not in gaps
    assert "deficiência" not in gaps
    assert "nexo causal" not in gaps


def test_previdenciario_health_laudo_keeps_conditional_medical_recommendation():
    # "doença" isolada não demonstra incapacidade/deficiência; preserva-se a pendência.
    assert _previd_gaps(["Laudo sobre a doença da requerente."]) == ["Laudo sobre a doença da requerente."]

    gaps = " ".join(_previd_gaps(["Laudo sobre a doença que gera incapacidade da requerente."])).lower()
    assert "se invocado" in gaps
    assert "nexo causal" not in gaps


def test_previdenciario_independent_pendings_do_not_aggregate_into_medical_recommendation():
    pending = ["Juntar laudo contábil sobre a renda.", "Atualizar cadastro no posto de saúde."]
    gaps = _previd_gaps(pending)

    assert gaps == pending
    joined = " ".join(gaps).lower()
    assert "laudo/relatório médico" not in joined
    assert "incapacidade" not in joined


def test_previdenciario_bpc_por_idade_does_not_presume_medical_laudo():
    pending = [
        "Comprovar a idade mínima para o BPC ao idoso.",
        "Atualizar cadastro no posto de saúde.",
        "Juntar laudo contábil sobre a renda.",
    ]
    assert _previd_gaps(pending, description="BPC/LOAS por idade.") == pending

    single = ["Laudo médico para o BPC por idade."]
    gaps = _previd_gaps(single, description="BPC/LOAS por idade.")
    assert gaps == single
    assert "incapacidade" not in " ".join(gaps).lower()


def test_previdenciario_medical_recommendation_kept_when_purpose_is_demonstrated():
    for issue in (
        "BPC por idade, mas há laudo médico de deficiência a juntar.",
        "Juntar laudo sobre a doença incapacitante.",
        "Necessário relatório médico atualizado para comprovar a incapacidade laboral.",
    ):
        gaps = " ".join(_previd_gaps([issue])).lower()
        assert "laudo/relatório médico" in gaps, issue
        assert "nexo causal" not in gaps, issue


def test_previdenciario_generic_medical_report_is_preserved_without_specialized_recommendation():
    pending = ["Necessário relatório médico atualizado."]
    gaps = _previd_gaps(pending)
    assert gaps == pending
    assert "incapacidade" not in " ".join(gaps).lower()


def test_previdenciario_mixed_medical_pendings_are_evaluated_individually():
    gaps = _previd_gaps(
        ["Necessário relatório médico atualizado.", "Laudo médico sobre a deficiência.", "Juntar CadÚnico."]
    )
    assert gaps == [
        "Necessário relatório médico atualizado.",
        _INCAPACITY_LABEL,
        "Juntar CadÚnico.",
    ]


def test_previdenciario_negated_incapacity_preserves_original_pending():
    for pending in (
        "Não há incapacidade; juntar relatório médico apenas para histórico.",
        "Sem deficiência alegada; relatório médico só para histórico.",
        "Incapacidade afastada; juntar relatório médico para histórico.",
    ):
        gaps = _previd_gaps([pending])
        assert gaps == [pending], pending
        assert _INCAPACITY_LABEL not in gaps


def test_previdenciario_absence_of_proof_is_not_negation_of_incapacity():
    for pending in (
        "Não há comprovação da incapacidade; juntar relatório médico.",
        "Incapacidade ainda não comprovada documentalmente; juntar laudo médico.",
        "Ausência de laudo que demonstre a incapacidade; juntar relatório médico.",
    ):
        assert _previd_gaps([pending]) == [_INCAPACITY_LABEL], pending


def test_previdenciario_distinct_negation_and_affirmation_keep_specialized_recommendation():
    gaps = _previd_gaps(["Não há incapacidade laboral, mas juntar laudo médico da deficiência."])
    assert gaps == [_INCAPACITY_LABEL]


def test_previdenciario_negated_and_affirmed_pendings_mixed():
    gaps = _previd_gaps(
        [
            "Não há incapacidade; juntar relatório médico apenas para histórico.",
            "Necessário relatório médico atualizado para comprovar a incapacidade laboral.",
            "Juntar CadÚnico.",
        ]
    )
    assert gaps == [
        "Não há incapacidade; juntar relatório médico apenas para histórico.",
        _INCAPACITY_LABEL,
        "Juntar CadÚnico.",
    ]
