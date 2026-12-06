"""Reviewed fleet DC reservations, separate from ASIC sensors and power writes.

This is an admission calculation over operator-reviewed envelopes. It cannot
verify an external review, measure wall power, enforce a hardware power cap or
account for arbitrary loads launched outside the attended queue.
"""
from copy import deepcopy
from hashlib import sha256
import json
import re

from .sysfs import BDF, ControlError

UW_PER_WATT = 1_000_000
EXPERIMENT_WATTS = (150, 175, 200, 250, 300)


def positive(value):
    return type(value) is int and 0 < value <= 10**12


def preview(card_watts, host_reserve_watts, host_budget_watts):
    """Budget arithmetic only. Research targets never become reviewed limits."""
    if (not isinstance(card_watts, list) or not 1 <= len(card_watts) <= 8 or
            any(not positive(v) for v in [*card_watts, host_reserve_watts, host_budget_watts])):
        raise ValueError('one to eight positive whole-watt card budgets and explicit host budgets required')
    total = sum(card_watts) + host_reserve_watts
    return {'status': 'PREVIEW_ONLY', 'scope': 'unapproved electrical budget arithmetic',
            'card_watts': card_watts, 'host_reserve_watts': host_reserve_watts,
            'host_budget_watts': host_budget_watts, 'reserved_total_watts': total,
            'budget_fits': total <= host_budget_watts, 'headroom_watts': host_budget_watts-total,
            'measured_host_watts': None, 'runtime_write_authority': False,
            'gpu_execution': 'NOT_RUN'}


class ElectricalBudget:
    def __init__(self, document):
        required = {'schema', 'accounting_basis', 'host_budget_uW', 'host_reserve_uW', 'cards', 'review'}
        if (not isinstance(document, dict) or set(document) != required or type(document['schema']) is not int or document['schema'] != 1 or
                document['accounting_basis'] != 'DC_output_reservation' or
                not positive(document['host_budget_uW']) or not positive(document['host_reserve_uW'])):
            raise ControlError('explicit fleet DC-output budget and non-GPU reserve required')
        review = document['review']
        if (not isinstance(review, dict) or set(review) != {'proposed_by', 'reviewed_by', 'evidence'} or
                any(not isinstance(v, str) or not v.strip() or len(v) > 4096 for v in review.values()) or
                review['proposed_by'].strip().casefold() == review['reviewed_by'].strip().casefold()):
            raise ControlError('distinct proposer and independent reviewer with evidence reference required')
        cards = document['cards']
        if not isinstance(cards, list) or not 1 <= len(cards) <= 8:
            raise ControlError('explicit installed-card envelopes required')
        for card in cards:
            if (not isinstance(card, dict) or set(card) != {'board', 'bdf', 'fingerprint', 'board_budget_uW', 'monitoring_policy_sha256'} or
                    not isinstance(card['board'], str) or not re.fullmatch(r'MI25-[A-H]', card['board']) or
                    not isinstance(card['bdf'], str) or not BDF.fullmatch(card['bdf']) or
                    any(not isinstance(card[k], str) or not re.fullmatch(r'[0-9a-f]{64}', card[k])
                        for k in ('fingerprint', 'monitoring_policy_sha256')) or not positive(card['board_budget_uW'])):
                raise ControlError('bound board identity, reviewed envelope and thermal-policy digest required')
        if any(len({c[k] for c in cards}) != len(cards) for k in ('board', 'bdf', 'fingerprint')):
            raise ControlError('duplicate physical card in electrical budget')
        self.document = deepcopy(document)
        self.cards = {c['bdf']: c for c in self.document['cards']}

    def assess(self, devices):
        """Always reserve the entire installed fleet, including excluded/idle GPUs."""
        identities = [(d.get('identity', {}).get('bdf', d.get('bdf')), d.get('fingerprint')) for d in devices]
        if (len(identities) != len(self.cards) or len({bdf for bdf, _ in identities}) != len(identities) or
                any(bdf not in self.cards or fingerprint != self.cards[bdf]['fingerprint'] for bdf, fingerprint in identities)):
            raise ControlError('electrical policy does not match the complete installed MI25 fleet')
        total = self.document['host_reserve_uW'] + sum(c['board_budget_uW'] for c in self.cards.values())
        ceiling = self.document['host_budget_uW']
        return {'status': 'PASS' if total <= ceiling else 'BLOCKED',
                'scope': 'reviewed DC reservation preflight; external review is operator-attested',
                'accounting_basis': self.document['accounting_basis'],
                'cards': [{'board': c['board'], 'bdf': c['bdf'], 'reserved_watts': c['board_budget_uW']/UW_PER_WATT}
                          for c in self.cards.values()],
                'host_reserve_watts': self.document['host_reserve_uW']/UW_PER_WATT,
                'host_budget_watts': ceiling/UW_PER_WATT, 'reserved_total_watts': total/UW_PER_WATT,
                'headroom_watts': (ceiling-total)/UW_PER_WATT,
                'reason': None if total <= ceiling else 'complete fleet envelopes plus host reserve exceed reviewed host budget',
                'review': self.document['review'], 'measured_host_watts': None,
                'sensor_interpretation': 'ASIC power telemetry is not total-board or host power',
                'runtime_write_authority': False, 'hardware_certification': 'NOT_RUN'}

    def bind_monitoring(self, states):
        """The independent review must bind each actual Stock monitoring policy."""
        found = set()
        for state in states:
            binding = state.get('binding') or {}
            bdf = binding.get('bdf')
            if bdf not in self.cards or bdf in found:
                raise ControlError('one independent Stock record for every electrical-policy card required')
            card = self.cards[bdf]
            monitoring = state.get('monitoring_policy') or {}
            # stock.digest binds original policy file bytes. Also verify the
            # embedded document against the admitted hash using canonical JSON
            # recorded at intake; old states without this binding must re-intake.
            document = monitoring.get('document')
            canonical = sha256(json.dumps(document, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest()
            if (state.get('board') != card['board'] or binding.get('fingerprint') != card['fingerprint'] or
                    monitoring.get('sha256') != card['monitoring_policy_sha256'] or
                    monitoring.get('document_sha256') != canonical):
                raise ControlError('reviewed electrical/thermal policy differs from Stock monitoring intake')
            found.add(bdf)
        if found != set(self.cards):
            raise ControlError('complete installed-fleet Stock monitoring records required')
