---
title: "OpenID Federation Trust Method for JWT Authorization Grants"
abbrev: "Federation Trust Method"
docname: draft-mcguinness-oauth-id-assertion-federation-latest
date: 2026-12-18
category: std
submissiontype: IETF
v: 3

ipr: trust200902
area: "Security"
workgroup: "Web Authorization Protocol"
keyword:
  - OAuth
  - JWT authorization grants
  - identity assertion
  - OpenID Federation

stand_alone: true
pi: [toc, sortrefs, symrefs]

author:
  -
    name: Karl McGuinness
    organization: Independent
    email: public@karlmcguinness.com

normative:
  OIDF-FEDERATION:
    title: "OpenID Federation 1.1"
    target: https://openid.net/specs/openid-federation-1_1.html
    date: 2026-05-05
  OIDF-FEDERATION-CONNECT:
    title: "OpenID Federation for OpenID Connect 1.1"
    target: https://openid.net/specs/openid-federation-connect-1_1.html
    date: 2026-05-05
  TRUST-FRAMEWORK:
    title: "OAuth Trust Framework for JWT Authorization Grants"
    target: https://datatracker.ietf.org/doc/draft-mcguinness-oauth-id-assertion-framework/
    date: false

informative:
  RFC8414:
  ID-JAG: I-D.ietf-oauth-identity-assertion-authz-grant
  OIDF-WKB:
    title: "OpenID Federation Well-Known Binding 1.0 - Draft 00"
    target: https://openid.net/specs/openid-federation-well-known-binding-1_0.html
    date: 2026-12-07
    author:
      - name: Dick Hardt
        ins: D. Hardt
  DAI:
    title: "OAuth Domain-Authorized Issuer Trust Method"
    target: https://datatracker.ietf.org/doc/draft-mcguinness-oauth-domain-authorized-issuer/
    date: false
---

--- abstract

This document defines the `openid_federation` Trust Method, which
extends the OAuth Trust Framework for JWT Authorization Grants. A
Resource Authorization Server uses it to authenticate the Grant
Issuer of an assertion through an OpenID Federation trust chain,
the key source that chain identifies, and any Trust Marks its
Trust Policy requires.

--- middle

# Introduction

A client presents an Identity Assertion JWT Authorization Grant
(ID-JAG) {{ID-JAG}} for `alice@example.com`. The Resource
Authorization Server needs to know whether the Grant Issuer that
signed it belongs to an ecosystem the server recognizes, and which
keys it can trust for that signature.

This document defines `openid_federation`, a Trust Method that
extends the OAuth Trust Framework for JWT Authorization Grants
{{TRUST-FRAMEWORK}}. It uses OpenID Federation {{OIDF-FEDERATION}}
to authenticate the Grant Issuer ({{trust-method-openid-federation}}).
It checks a trust chain to a listed trust anchor, verifies any Trust
Marks the policy requires ({{federation-checks}}), and uses the
resulting metadata to identify the issuer's verification key source.
It does not establish
the issuer's authority over `example.com`. A namespace method such
as {{DAI}} can establish that authority.

{{example-federation-walkthrough}} illustrates the method.

# Conventions and Terminology

{::boilerplate bcp14-tagged}

This document uses the terminology of Section 2 of
{{TRUST-FRAMEWORK}} and of {{OIDF-FEDERATION}}.

# Federation Checks {#federation-checks}

The method evaluates a federation Entity called the leaf, the
Grant Issuer ({{trust-method-openid-federation}}).

Process `jwks`, `jwks_uri`, and `signed_jwks_uri` in the leaf's
policy-applied metadata under Section 5.2.1 of {{OIDF-FEDERATION}}.
For `jwks_uri`, the chain authenticates the URI. The JWK Set itself
relies on HTTPS unless separately bound
({{trust-method-openid-federation}}).

## Parameters {#federation-members}

The method takes these parameters in addition to `method`.

`trust_anchors`
: REQUIRED. Nonempty array of strings, each a trust anchor Entity
  Identifier.
  The Resource Authorization Server obtains each anchor's initial
  public keys securely out of band (Section 4 of {{OIDF-FEDERATION}}).
  The anchor's Entity Configuration alone cannot establish trust.
  A chain to an anchor whose keys the server lacks is Indeterminate.
  See {{trust-anchor-rollover}} for key changes.

`trust_marks`
: OPTIONAL. Nonempty array of requirement objects with these
  members.

  `trust_mark_type`
  : REQUIRED. String identifying the Trust Mark type.

  `issuer`
  : OPTIONAL. String containing the Trust Mark Issuer's Entity
    Identifier. If present, only a Trust Mark whose JWT has that
    `iss` value qualifies. If absent, the Trust Mark JWT's `iss` MUST
    appear in the terminal trust anchor's `trust_mark_issuers` array
    for this type. A missing or empty array then fails the requirement.
    This narrows Section 3.1.2 of {{OIDF-FEDERATION}}, which
    permits any issuer for an empty array.

The Trust Policy governs enforcement. A Resource Authorization
Server that also advertises Trust Mark requirements in discovery
metadata SHOULD keep them consistent with the policy.

## Chain Requirements {#federation-chain-requirements}

Follow {{OIDF-FEDERATION}} for chain validation (Section 10.2),
metadata policy resolution (Section 6.1), and Trust Mark validation
(Section 7.3). The Resource Authorization Server MUST verify that
a single chain satisfies all the checks below and the method's own
requirements. It cannot combine metadata, keys, or Trust Marks from
different leaf chains.

- **Trust anchor.** The terminal trust anchor's Entity Identifier
  MUST exactly match a `trust_anchors` entry. Failure to build
  a chain to one listed anchor does not preclude trying another
  (Section 3.3 of {{TRUST-FRAMEWORK}}).
- **Trust Marks.** For each `trust_marks` requirement, at least one
  Trust Mark in the leaf's Entity Configuration MUST validate and
  meet the issuer rule in {{federation-members}}.
  The JWT's `trust_mark_type` MUST match both the enclosing entry
  and the requirement. Before validating the Trust Mark, the server
  MUST establish trust in its issuer through a chain to the same
  trust anchor as the leaf.

An object in the leaf's policy-applied metadata declares the
corresponding Entity Type, even if empty. The applicable federation
metadata validation rules still apply.

## Lookup States and Caching {#federation-lookup-states}

Classify the chain lookup under Section 3.4 of {{TRUST-FRAMEWORK}}.

Affirmative:
: A validated chain reaches a listed trust anchor, and every
  retrieval the method requires succeeds.

Negative:
: Fetching the leaf's Entity Configuration returns HTTP 404 or
  410, every Superior in the leaf's `authority_hints` returns
  `not_found` for the leaf at its fetch endpoint (Sections 8.1.2
  and 8.9 of {{OIDF-FEDERATION}}), or every path through the
  leaf's `authority_hints` resolves and none reaches a listed
  anchor.

Indeterminate:
: Any other failure to obtain or validate the chain, including a
  timeout, a path that fails to resolve or is not followed because
  of a limit, an unavailable verification key, or an expired
  statement that cannot be refreshed.

A chain that satisfies all requirements of this method is
sufficient. Failure to resolve another candidate chain does not
invalidate that result ({{federation-chain-requirements}}).

Only an Affirmative chain can satisfy the method. A chain can
remain Affirmative while the method fails, for example if the leaf
lacks a permitted Entity Type, no key verifies the signature, or
no valid Trust Mark meets a requirement.

The lookup is Indeterminate if no qualifying key source is available,
the key binding cannot be verified, or a required retrieval fails.
Such retrievals include keys, a Trust Mark Issuer's chain, and any
Trust Mark Status response the server relies on. Section 5.3 of
{{TRUST-FRAMEWORK}} limits all fetches, including those for Entity
Configurations and statements reached through `authority_hints`.

The server resolves the chain before it can verify the assertion's
signature, so the unverified `iss` and the leaf's `authority_hints`
select these fetches. The server MUST limit the number of
`authority_hints` it follows and MUST apply a global rate limit to
chain resolution (see Section 18.1 of {{OIDF-FEDERATION}}).

Cache Entity Statements only until their own `exp`, subject to the
Resource Authorization Server's local cache limit. The server
MUST NOT use a cached chain past its earliest `exp` (Section 10.4
of {{OIDF-FEDERATION}}), or any cached Entity Statement or key set
more than 24 hours after its own retrieval. Building a chain from
cached statements does not restart that period. No Indeterminate
outcome permits stale use, and an Indeterminate lookup never extends
these limits (Section 3.4.2 of {{TRUST-FRAMEWORK}}). An HTTP 404 or
410 for the leaf's Entity Configuration, or `not_found` from every
Superior, ends use of any cached chain and key set for the leaf, and
of any cached Entity Statement whose `sub` is the leaf. A Negative
result because no chain reaches a listed anchor applies only to the
policy being evaluated.

Whenever the server revalidates a chain, it MUST revalidate
each Trust Mark it relies on. For a Trust Mark without `exp`, this
includes checking the issuer's Trust Mark Status endpoint if
published (Section 8.4 of {{OIDF-FEDERATION}}). A Trust Mark whose
status is not `active` cannot satisfy a requirement, and a Trust
Mark cannot be used past its own `exp`.

# The `openid_federation` Trust Method {#trust-method-openid-federation}

For `openid_federation`, the leaf is the Grant Issuer.
Its Entity Identifier is the assertion's `iss` value (Section 2
of {{TRUST-FRAMEWORK}}). The method applies {{federation-checks}}
with the parameters in {{federation-members}}.

~~~ json
{
  "method": "openid_federation",
  "trust_anchors": ["https://federation.example.org"],
  "trust_marks": [
    {
      "trust_mark_type": "https://federation.example.org/tm/loa3",
      "issuer": "https://federation.example.org"
    }
  ]
}
~~~

The leaf's policy-applied metadata MUST declare `openid_provider`
or `oauth_authorization_server` (Sections 5.1.2 and 5.1.3 of
{{OIDF-FEDERATION-CONNECT}}).

The Resource Authorization Server MUST verify the assertion's
signature with a key from a source bound to the leaf through the
validated chain. Select the key source as follows.

1. If either Entity Type supplies a key source in the policy-applied
   metadata, use only sources from that metadata
   ({{federation-checks}}). When both types supply sources, either
   is eligible ({{superior-key-substitution}}). Failure to retrieve or
   validate a source MUST NOT trigger fallback to an extension.
2. If neither type supplies a source, the server can use an
   extension of this method. Extensions MAY define additional
   sources bound to the leaf through the validated chain.

The server MUST NOT use any other JWK Set. An attacker who controls
the issuer's {{RFC8414}} metadata could otherwise substitute an
unbound `jwks_uri`. If no qualifying source is available or its
binding cannot be verified, the outcome is Indeterminate
({{federation-lookup-states}}).

**Well-Known Binding.** An optional extension, {{OIDF-WKB}}, binds
a well-known document and its referenced JWK Set by digests in the
leaf's Entity Configuration. It can serve as the step 2 extension,
letting an {{RFC8414}} authorization server bind its existing JWK Set
when neither Entity Type supplies a key source. If the server
applies this binding to a `jwks_uri` in the federation metadata, a
failed binding invalidates that key source.

Federation `metadata_policy` does not constrain members carried
only in a digest-bound document. A Superior can require a member
such as `jwks_uri` in the Entity Type metadata by marking it
`essential` (Section 6.1.3.1.7 of {{OIDF-FEDERATION}}). Step 1
then governs key selection.

For a missing Trust Mark, the server returns the error specified
in Section 5.2 of {{TRUST-FRAMEWORK}}. The `trust_mark_required`
response in Section 8.4 of {{OIDF-WKB}} would disclose the missing
types to the client.

# Security Considerations

The security considerations of {{TRUST-FRAMEWORK}} and
{{OIDF-FEDERATION}} apply.

## Trust Anchor Key Rollover {#trust-anchor-rollover}

A compromised trust anchor key can introduce a replacement
immediately. The rollover procedure in Section 11.2 of
{{OIDF-FEDERATION}} has no mandatory hold-down period. Routine
rollover alone cannot recover from such a compromise.

Resource Authorization Servers SHOULD obtain trust anchor keys
through an independent channel when the Federation Operator
provides one (Section 11.3 of {{OIDF-FEDERATION}}).

## Key Substitution by a Superior {#superior-key-substitution}

An Immediate Superior can supply a leaf's metadata (Section 3.1.1
of {{OIDF-FEDERATION}}). A compromised intermediate or trust anchor
can therefore substitute keys and impersonate an issuer beneath
it. If a domain already authorizes the issuer, both issuer
authentication and namespace authorization can succeed despite the
substitution (Section 7.4 of {{TRUST-FRAMEWORK}}).

A Superior restricting an issuer's key source needs to constrain
both `openid_provider` and `oauth_authorization_server` metadata.
Otherwise the leaf can supply an unconstrained source through the
other type ({{trust-method-openid-federation}}).

## Withdrawal Latency {#federation-withdrawal-latency}

A cached chain or key set can delay detection of an issuer's removal
from the federation, or of a key change, until the limits in
{{federation-lookup-states}} end it, at most 24 hours after
retrieval. Removal does not revoke assertions or tokens already
accepted.

# Privacy Considerations

The privacy considerations of {{TRUST-FRAMEWORK}} and
{{OIDF-FEDERATION}} apply.

# IANA Considerations {#iana-methods}

IANA is requested to register the following entry in the JWT Grant
Trust Methods registry (Section 10.3 of {{TRUST-FRAMEWORK}}).

Identifier:
: `openid_federation`

Category:
: `issuer_authentication`

Parameters:
: `trust_anchors` (REQUIRED array of strings) and `trust_marks`
  (OPTIONAL array of objects), defined in {{federation-members}}

Change Controller:
: IETF

Reference:
: {{trust-method-openid-federation}} of this document

--- back

# OpenID Federation Walkthrough {#example-federation-walkthrough}

This non-normative example uses the policy in Section 1.1 of
{{TRUST-FRAMEWORK}}, which requires both federation membership and
domain authorization for `alice@example.com`, with the
`openid_federation` object from {{trust-method-openid-federation}}.
That object adds a Trust Mark requirement.

The issuer's Entity Configuration names its Immediate Superior,
key source, and Trust Mark. These excerpts omit unrelated claims
and abbreviate signed values.

~~~ json
{
  "iss": "https://idp.example.com",
  "sub": "https://idp.example.com",
  "authority_hints": ["https://sector.example.org"],
  "metadata": {
    "openid_provider": {
      "issuer": "https://idp.example.com",
      "jwks_uri": "https://idp.example.com/jwks"
    }
  },
  "trust_marks": [
    {
      "trust_mark_type": "https://federation.example.org/tm/loa3",
      "trust_mark": "eyJ...(JWT signed by federation.example.org)"
    }
  ]
}
~~~

The `trust_mark` JWT has `typ` set to `trust-mark+jwt` and this
payload.

~~~ json
{
  "iss": "https://federation.example.org",
  "sub": "https://idp.example.com",
  "trust_mark_type": "https://federation.example.org/tm/loa3",
  "iat": 1790236800,
  "exp": 1821772800
}
~~~

The JWT names the leaf in `sub`, the required issuer in `iss`, and
the same Trust Mark type as the policy and the enclosing entry
({{federation-chain-requirements}}). Here the trust anchor itself
issued the Trust Mark. The server verifies the signature with the
anchor's trusted Federation Entity Key identified by the JWT's `kid`.

The intermediate's Subordinate Statement constrains `issuer` and
requires `jwks_uri` (Section 6.1 of {{OIDF-FEDERATION}}).

~~~ json
{
  "iss": "https://sector.example.org",
  "sub": "https://idp.example.com",
  "metadata_policy": {
    "openid_provider": {
      "issuer": { "value": "https://idp.example.com" },
      "jwks_uri": { "essential": true }
    }
  }
}
~~~

**Verification.** An ID-JAG from `https://idp.example.com` contains
`email` set to `alice@example.com` and `email_verified` set to
`true`. The Resource Authorization Server performs these checks.

1. Validate the issuer's chain through `https://sector.example.org`
   to `https://federation.example.org`. Apply the metadata policy
   and validate the required Trust Mark.
2. Verify the ID-JAG signature using the JWK Set at the `jwks_uri`
   in the resulting `openid_provider` metadata
   ({{trust-method-openid-federation}}).
3. Check that the policy published by `example.com` authorizes
   `https://idp.example.com` under {{DAI}}.

Both categories pass. If the remaining grant and local access
checks succeed, the server issues an access token.

The server returns `invalid_grant` if no chain reaches the listed
anchor, the required Trust Mark is missing, the federation keys
fail to verify the signature, or the domain policy omits the issuer.
A separate key set from OAuth discovery cannot override a signature
failure.

# Open Issues {#questions}
{: removeInRFC="true"}

- **Issuer-supplied trust chains.** Should the server ignore a
  `trust_chain` header in a grant or validate the supplied chain
  only if every Entity Statement was issued within the preceding
  24 hours?
  See [issue #77](https://github.com/mcguinness/draft-mcguinness-oauth-id-assertion-framework/issues/77).

- **Trust Mark revocation.** When revalidating a chain, should the
  server check a Trust Mark Issuer's published status endpoint even
  for a Trust Mark with an `exp` claim
  ({{federation-lookup-states}})?
  See [issue #78](https://github.com/mcguinness/draft-mcguinness-oauth-id-assertion-framework/issues/78).

# Document History

This non-normative appendix will be removed before publication.
Numbers in parentheses refer to issues and pull requests in the
[shared tracker](https://github.com/mcguinness/draft-mcguinness-oauth-id-assertion-framework/issues).

-00

  * Initial version: the `openid_federation` method and walkthrough
    from {{TRUST-FRAMEWORK}} (#38), updated for OpenID Federation 1.1
    (#20). Client recognition (#32) is left to a separate document
    (#47).
