#!/usr/bin/env python3
from __future__ import annotations

import sys
from typing import Dict, List, Sequence

CONFIGS: Dict[str, Dict[str, object]] = {
  "ow_cpa": {
    "description": "Rank challenge-state and oracle-query facts for OW-CPA style secrecy goals.",
    "patterns": {
      "ow_value_notequal": [
        ["St_AsymCtxt( 'challenge'", "St_ChallengePk", "Raw_ChallengePk", "St_ChallengeKey", "Raw_ChallengeKey"],
        ["St_AsymCtxt( 'oracle'", "St_OracleCipher", "Raw_OracleCipher"],
        ["Notequalvalue"],
        ["KU("]
      ],
      "secret_sender_message": [
        ["Secret("],
        ["Role('Sender')", "Role(\"Sender\")"],
        ["K("]
      ],
      "ow_m_secret": [
        ["Secretmessage("],
        ["St_AsymCtxt( 'challenge'", "St_ChallengePlain", "Raw_ChallengePlain"],
        ["K("]
      ]
    }
  },
  "ind_cpa": {
    "description": "Rank challenge-pair and oracle-pair facts for IND-CPA style queries.",
    "patterns": {
      "ind_value_notequal": [
        ["St_LRState( 'challenge'", "St_ChallengePairPk", "Raw_ChallengePairPk", "St_ChallengePair", "Raw_ChallengePair"],
        ["St_LRState( 'oracle'", "St_OraclePair", "Raw_OraclePair"],
        ["Notequalvalue"],
        ["KU("]
      ],
      "ind_sender_pair_secret": [
        ["LRChallenge("],
        ["LeftMessage(", "RightMessage("],
        ["K("]
      ],
      "ind_pair_secret": [
        ["SecretPair("],
        ["St_LRState( 'challenge'", "St_ChallengePairPk", "Raw_ChallengePairPk", "St_ChallengePair", "Raw_ChallengePair"],
        ["K("]
      ]
    }
  },
  "ind_cca": {
    "description": "Rank challenge-cipher, oracle-decrypt, and witness facts for IND-CCA style proof search.",
    "patterns": {
      "indcca_value_notequal": [
        ["St_CCAState( 'challenge'", "St_ChallengeCipher(", "Raw_ChallengeCipher("],
        ["St_CCAState( 'decrypted'", "St_OracleDecrypt(", "Raw_OracleDecrypt("],
        ["DistinctCipherPair(", "Notequalvalue("],
        ["KU("]
      ],
      "cca_sender_secret": [
        ["Secret("],
        ["Role('Sender')", "Role(\"Sender\")"],
        ["K("]
      ],
      "cca_challenge_plaintext_secret": [
        ["Secretmessage("],
        ["St_CCAState( 'challenge'", "St_ChallengePlain(", "Raw_ChallengePlain(", "St_ChallengeCipher(", "Raw_ChallengeCipher("],
        ["K("]
      ]
    }
  },
  "int_ctxt": {
    "description": "Rank issued-cipher, verification, and oracle-issued facts for INT-CTXT style integrity proofs.",
    "patterns": {
      "intctxt_value_notequal": [
        ["CipherIssued("],
        ["St_Aead( 'issued'", "St_IssuedCipher", "Raw_IssuedCipher"],
        ["St_Flag( 'oracle_verified'", "OracleVerifiedCipher(", "VerifiedCipher("],
        ["ForeignCipherPair(", "Notequalvalue("],
        ["K("]
      ],
      "ciphertext_integrity": [
        ["VerifiedCipher("],
        ["CipherIssued("],
        ["St_Aead( 'issued'", "St_IssuedCipher", "Raw_IssuedCipher"],
        ["St_Flag( 'oracle_verified'", "St_Aead( 'oracle'", "OracleVerifiedCipher(", "St_OracleIssuedCipher", "Raw_OracleIssuedCipher"],
        ["K("]
      ],
      "payload_secrecy": [
        ["Secret("],
        ["St_Aead( 'issued'", "Authentic(", "OraclePayload("] ,
        ["K("]
      ]
    }
  },
  "euf_cma": {
    "description": "Rank signed-message, oracle-signature, and verification facts for EUF-CMA style proofs.",
    "patterns": {
      "existential_unforgeability": [
        ["Verified("],
        ["Signed("],
        ["St_SigState( 'Sender'", "St_SignedMessage", "Raw_SignedMessage"],
        ["St_SigState( 'Oracle'", "St_OracleSignature", "Raw_OracleSignature"],
        ["K("]
      ],
      "messages_authentication": [
        ["Authentic("],
        ["Send("],
        ["Signed("],
        ["St_SigState( 'Sender'", "OracleVerified("] ,
        ["K("]
      ],
      "sign_verify": [
        ["Eq(verify"],
        ["Verified("],
        ["Authentic("],
        ["Send("],
        ["K("]
      ]
    }
  },
  "case_1": {
    "description": "Rank request/ack challenge and oracle facts for the asymmetric transfer case.",
    "patterns": {
      "request_notequal": [
        ["St_ReqState( 'challenge'"],
        ["St_ReqState( 'oracle'"],
        ["Notequalvalue("],
        ["K("]
      ],
      "request_secrecy": [
        ["SecretReq("],
        ["ClientSend("],
        ["K("]
      ],
      "request_noninjective_agreement": [
        ["Commit("],
        ["Run("],
        ["Delivered("],
        ["K("]
      ]
    }
  },
  "case_2": {
    "description": "Rank AEAD sender/oracle packet facts for the packet acceptance transfer case.",
    "patterns": {
      "packet_notequal": [
        ["St_AeadTransfer( 'sender'"],
        ["St_AeadTransfer( 'oracle'"],
        ["St_OracleVerifiedCipher("],
        ["Notequalvalue("],
        ["K("]
      ],
      "payload_secrecy": [
        ["SecretPayload("],
        ["SendPacket("],
        ["K("]
      ],
      "packet_authentication": [
        ["AuthenticPacket("],
        ["SendPacket("],
        ["PacketAccepted("],
        ["K("]
      ]
    }
  },
  "case_3": {
    "description": "Rank issued/oracle grant facts for the signed grant transfer case.",
    "patterns": {
      "grant_unforgeability": [
        ["VerifiedGrant("],
        ["Issue("],
        ["St_GrantState( 'issued'"],
        ["K("]
      ],
      "grant_authentication": [
        ["AuthenticGrant("],
        ["Issue("],
        ["St_GrantState( 'issued'"],
        ["K("]
      ],
      "grant_commit_origin": [
        ["GrantCommit("],
        ["VerifiedGrant("],
        ["St_GrantState( 'accepted'"],
        ["K("]
      ]
    }
  }
}


def normalize_patterns(config: Dict[str, object], lemma: str) -> List[List[str]]:
    lemma_patterns = config.get("patterns", {})
    if isinstance(lemma_patterns, dict) and lemma in lemma_patterns:
        return list(lemma_patterns[lemma])
    default_patterns = config.get("default_patterns", [])
    return list(default_patterns)


def bucket_index(line: str, pattern_groups: Sequence[Sequence[str]]) -> int:
    for idx, group in enumerate(pattern_groups):
        if any(p in line for p in group):
            return idx
    return len(pattern_groups)


def rank_lines(lines: Sequence[str], pattern_groups: Sequence[Sequence[str]]) -> List[str]:
    buckets: List[List[str]] = [[] for _ in range(len(pattern_groups) + 1)]
    for line in lines:
        if ":" not in line:
            continue
        line_no = line.split(":", 1)[0].strip()
        if not line_no or not line_no.isdigit():
            continue
        idx = bucket_index(line, pattern_groups)
        buckets[idx].append(line_no)
    ranked: List[str] = []
    seen = set()
    for bucket in buckets:
        for item in bucket:
            if item not in seen:
                ranked.append(item)
                seen.add(item)
    return ranked


def main(benchmark: str) -> int:
    config = CONFIGS.get(benchmark)
    if not config:
        return 0
    lemma = sys.argv[1] if len(sys.argv) > 1 else ""
    lines = sys.stdin.readlines()
    pattern_groups = normalize_patterns(config, lemma)
    for line_no in rank_lines(lines, pattern_groups):
        print(line_no)
    return 0


if __name__ == "__main__":
    benchmark_arg = sys.argv[2] if len(sys.argv) > 2 else ""
    raise SystemExit(main(benchmark_arg))
