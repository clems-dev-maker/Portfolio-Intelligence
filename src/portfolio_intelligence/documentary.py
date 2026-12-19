"""Deterministic local review queue; never an issuer authentication."""

def add_documentary_actions(frame):
    result = frame.copy()
    actions = []
    for r in result.itertuples():
        if r.documentary_readiness == 'REVUE_LOCALE_COMPLETE':
            action = 'REVUE_INDEPENDANTE_REQUISE'
        elif r.identity_status == 'NON_DOCUMENTE':
            action = 'DOCUMENTER_IDENTITE'
        elif r.identity_status != 'REVUE_MANUELLE' or r.mandate_status != 'REVUE_MANUELLE':
            action = 'REVOIR_IDENTITE_MANDAT'
        elif r.registry_source_status != 'DOMAINE_COHERENT' or r.registry_evidence_status != 'REVUE_DECLAREE' or r.registry_content_status != 'MENTIONS_RETROUVEES':
            action = 'REVOIR_PREUVE_REGISTRE'
        elif r.composition_status != 'CONTROLE_STRUCTURE_OK':
            action = 'DOCUMENTER_COMPOSITION'
        else:
            action = 'REVOIR_PREUVE_COMPOSITION'
        actions.append(action)
    result['documentary_next_action'] = actions
    return result


def smart_beta_queue(frame):
    from .official_etf import FACTORS
    return frame.loc[frame.symbol.isin(FACTORS) & frame.documentary_readiness.ne('FICTIF_NON_APPLICABLE'), ['symbol','name','factor','documentary_readiness','documentary_next_action','certification']].copy()
