---
title: "OpenID Federation Trust Methods for JWT Authorization Grants"
abbrev: "Federation Trust Methods"
docname: draft-mcguinness-oauth-id-assertion-federation-latest
date: 2026-11-16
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
  - client recognition

stand_alone: true
pi: [toc, sortrefs, symrefs]

author:
  -
    name: Karl McGuinness
    organization: Independent
    email: public@karlmcguinness.com

normative:
  RFC6749:
  RFC7521:
  RFC7523:
  RFC7591:
  RFC10070:
  RFC8414:
  RFC8705:
  OIDF-FEDERATION:
    title: "OpenID Federation 1.1"
    target: https://openid.net/specs/openid-federation-1_1.html
    date: 2026-05-05
  OIDF-FEDERATION-CONNECT:
    title: "OpenID Federation for OpenID Connect 1.1"
    target: https://openid.net/specs/openid-federation-connect-1_1.html
    date: 2026-05-05
  ID-JAG:
    title: "Identity Assertion JWT Authorization Grant"
    target: https://datatracker.ietf.org/doc/draft-ietf-oauth-identity-assertion-authz-grant/
    date: false
  TRUST-FRAMEWORK:
    title: "OAuth Trust Framework for JWT Authorization Grants"
    target: https://datatracker.ietf.org/doc/draft-mcguinness-oauth-id-assertion-framework/
    date: false

informative:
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
  I-D.shankarlingam-oauth-agent-dns-link:
    title: "Linking an Agent's DNS Name to its OAuth Client"
    target: https://datatracker.ietf.org/doc/draft-shankarlingam-oauth-agent-dns-link/
    date: false
  I-D.ietf-oauth-client-id-metadata-document:
    title: "OAuth Client ID Metadata Document"
    target: https://datatracker.ietf.org/doc/draft-ietf-oauth-client-id-metadata-document/
    date: false

---

--- abstract

This document defines two OpenID Federation Trust Methods that
extend the OAuth Trust Framework for JWT Authorization Grants. A
Resource Authorization Server uses `openid_federation` to
authenticate a Grant Issuer and `openid_federation_client` to
recognize the client presenting the assertion, even on its first
token request. This document also
defines the `client_recognition` category and the
`client_trust_methods` Trust Policy member.

--- middle

# Introduction

A client presents an Identity Assertion JWT Authorization Grant
(ID-JAG) {{ID-JAG}} for `alice@example.com` and authenticates with
a JWT. The Resource Authorization Server receives two signed JWTs.
Which keys can it trust for each signature?

This document defines two Trust Methods that extend the OAuth Trust
Framework for JWT Authorization Grants {{TRUST-FRAMEWORK}}. Both
use OpenID Federation {{OIDF-FEDERATION}} to establish trust in a
signing key.

- `openid_federation` authenticates the Grant Issuer that
  signed the ID-JAG ({{trust-method-openid-federation}}).
- `openid_federation_client` recognizes the client that signed
  the client assertion ({{trust-method-openid-federation-client}}).
  The client can also authenticate with mutual TLS.

Each method checks a trust chain to a listed trust anchor and any
Trust Marks the policy requires ({{federation-checks}}). Neither
establishes the issuer's authority over `example.com`. A namespace
method such as {{DAI}} can establish that authority.

{{example-federation-walkthrough}} illustrates issuer authentication.
{{example-client-recognition}} adds client recognition on a first
token request.

# Conventions and Terminology

{::boilerplate bcp14-tagged}

This document uses the terminology of Section 2 of
{{TRUST-FRAMEWORK}} and of {{OIDF-FEDERATION}}.

The token request's `client_id` is the value of its `client_id`
parameter. If the parameter is absent, use the client assertion's
`sub` claim ({{Section 4.2 of RFC7521}} and {{Section 3 of RFC7523}}).

# Federation Checks {#federation-checks}

Each method evaluates a federation Entity called the leaf.

| | `openid_federation` | `openid_federation_client` |
|-|-|-|
| Category | `issuer_authentication` | `client_recognition` |
| Leaf | Issuer named by `iss` | Authenticated client |
| Entity types | `openid_provider` or `oauth_authorization_server` | `oauth_client` if declared, otherwise `openid_relying_party` |
| Key source | Either type's metadata, or an extension if neither designates a source | Selected type's metadata only |
| Key use | Assertion signature | Client authentication |
| Details | {{trust-method-openid-federation}} | {{trust-method-openid-federation-client}} |

For both methods, process `jwks`, `jwks_uri`, and `signed_jwks_uri`
in the leaf's policy-applied metadata under Section 5.2.1 of
{{OIDF-FEDERATION}}. For `jwks_uri`, the chain authenticates the
URI. The JWK Set itself relies on HTTPS unless separately bound
({{trust-method-openid-federation}}).

## Members {#federation-members}

Both methods take these parameters in addition to `method`.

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
: A validated chain reaches a listed trust anchor.

Negative:
: Fetching the leaf's Entity Configuration returns HTTP 404 or
  410, the leaf's chains validate but none reaches a listed anchor,
  or every Superior in the leaf's `authority_hints` returns
  `not_found` for the leaf at its fetch endpoint (Sections 8.1.2
  and 8.9 of {{OIDF-FEDERATION}}).

Indeterminate:
: Any other failure to obtain or validate the chain, including a
  timeout, unavailable verification key, or expired statement that
  cannot be refreshed.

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

Cache Entity Statements only until their own `exp`, subject to the
consumer's local cache limit. A consumer MUST NOT use a cached chain
past its earliest `exp` (Section 10.4 of {{OIDF-FEDERATION}}) or
more than 24 hours after retrieval. The 24-hour limit also applies
to key sets. An Indeterminate lookup never extends these limits
(Section 3.4.2 of {{TRUST-FRAMEWORK}}).

Whenever the consumer revalidates a chain, it MUST revalidate
each Trust Mark it relies on. For a Trust Mark without `exp`, this
includes checking the issuer's Trust Mark Status endpoint if
published (Section 8.4 of {{OIDF-FEDERATION}}). A Trust Mark cannot
be used past its own `exp`.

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
signature with a key bound to the leaf through the validated
chain. Select the key source as follows.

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
when neither Entity Type supplies a key source. If a consumer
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

# Client Recognition {#client-recognition}

A Trust Policy can require client recognition in addition to issuer
checks. {{example-client-recognition}} shows how the server handles
a first token request.

## The `client_recognition` Category {#client-recognition-category}

The `client_recognition` category ({{iana-category}}) asks whether
an authority trusted by the Resource Authorization Server recognizes
the client presenting the assertion. The server identifies the
client through token endpoint authentication
({{client-recognition-processing}}).

Recognition neither establishes issuer trust nor authorizes the
client to act for a user. The grant profile binds the assertion to
the client. For ID-JAG, Section 4.4.1 of {{ID-JAG}} requires the
`client_id` claim to identify the authenticated client.

All evidence sources listed for this category are equally trusted,
as Section 3.3 of {{TRUST-FRAMEWORK}} states for
`issuer_authentication`. A `client_recognition` method
specification MAY accept evidence from any of them.

## The `client_trust_methods` Member {#client-trust-methods}

`client_trust_methods`
: OPTIONAL. Nonempty array of Trust Method objects in the
  `client_recognition` category ({{iana-member}}). A method from
  another category makes the policy malformed. When present, the
  member requires the authenticated client to satisfy at least
  one listed method (Section 3.2 of {{TRUST-FRAMEWORK}}).

A Trust Policy containing `client_trust_methods` MUST name it in
`crit`. Consumers that do not implement the member then reject the
policy under Section 4.3 of {{TRUST-FRAMEWORK}}. Without that entry,
they ignore the client requirements. A Resource Authorization
Server implementing this specification processes the member even
if the publisher omits it from `crit`.

## Processing {#client-recognition-processing}

**Client.** When choosing an issuer in step 4 of Section 5.1 of
{{TRUST-FRAMEWORK}}, the client also checks whether it can satisfy
`client_trust_methods`, if present.

**Resource Authorization Server.** The following stages extend
Section 5.2 of {{TRUST-FRAMEWORK}}. Stages 2 and 3 apply only if
the selected policy lists `client_trust_methods`. In that case,
the server MUST authenticate the client and evaluate client
recognition before framework step 2.

1. **Select and validate the policy.** The default policy applies
   independently of the client (Section 4.1 of {{TRUST-FRAMEWORK}}).
   A server with multiple policies selects the first applicable
   case below.

   - If the default policy lists `openid_federation_client` and
     the request's `client_id` is an `https` URL, use the default
     policy. The server MUST NOT select a policy without
     `client_trust_methods`, even for a registered URL.
   - Otherwise, if the request authenticates against a registration
     the server holds, use that client's policy.
   - Otherwise use the default policy. Naming a registered client
     does not authenticate it. Public clients cannot authenticate
     against their registration ({{Section 2.3 of RFC6749}}).

   The URL rule includes Explicit Registration that preserves the
   Entity Identifier (Section 12.2.2 of {{OIDF-FEDERATION-CONNECT}}).
   If `openid_federation_client` is the only listed client method,
   registered clients outside the federation with `https` identifiers
   cannot satisfy the default policy.

   Validate the selected policy and every Trust Method object,
   including those in `client_trust_methods`, before retrieving
   keys through a client recognition method.

2. **Authenticate the client.** Before authentication, the server
   MUST NOT perform any lookup except those a client recognition
   method needs to obtain the client's authentication keys.
   If the server cannot authenticate the client, it MUST return
   `invalid_client` ({{Section 5.2 of RFC6749}}). This narrows
   Section 4.4.1 of {{ID-JAG}}. Proof of possession of the key in
   the ID-JAG's `cnf` claim alone does not suffice.

3. **Recognize the client.** The server MUST evaluate
   `client_recognition` against the authenticated client, never
   against a claim in the assertion. This completes framework
   step 4 for this category.

4. **Process the assertion.** Continue with framework steps 2
   through 5, evaluating the remaining categories in step 4.

**Error precedence.** A policy error in stage 1 takes precedence
even if client authentication is missing. This includes any
unrecognized or malformed Trust Method object. Return the error
specified in Section 5.2 of {{TRUST-FRAMEWORK}}. Otherwise, errors
in client authentication or recognition, including client method
errors, take precedence over assertion processing errors.

## The `openid_federation_client` Trust Method {#trust-method-openid-federation-client}

The client is the leaf for {{federation-checks}}. When the policy
lists this method, it applies to every token request within the
scope of Section 5.2 of {{TRUST-FRAMEWORK}}, including the client's
first request.

~~~ json
{
  "method": "openid_federation_client",
  "trust_anchors": ["https://federation.example.org"]
}
~~~

**Client identifier.** The `client_id` MUST equal the `sub` of
the client's Entity Configuration by simple string comparison.
A `client_id` that is not an Entity Identifier (Section 1.2 of
{{OIDF-FEDERATION}}) yields Negative. An explicitly registered
client qualifies only if its `client_id` is its Entity Identifier.
This method uses the identifier convention of Automatic Registration
without imposing its client obligations (Section 12 of
{{OIDF-FEDERATION-CONNECT}}).

**Trust chain.** Resolve the client's chain and key set before
verifying client authentication. A client can supply a chain in
the `trust_chain` header parameter of its client assertion even
if it does not publish an Entity Configuration (Sections 4.3
and 9 of {{OIDF-FEDERATION}}). The Resource Authorization Server
MAY use the supplied chain after validating it under Section 10.2
of {{OIDF-FEDERATION}}. If any Entity Statement in it was issued
more than 24 hours ago, the server resolves the chain itself.
Without a published Entity Configuration or a valid supplied chain,
the method fails.

**Client metadata.** The leaf's policy-applied metadata MUST
declare `oauth_client` or `openid_relying_party` (Sections 5.1.4
and 5.1.1 of {{OIDF-FEDERATION-CONNECT}}). Use `oauth_client` when
declared, otherwise use `openid_relying_party`. Never combine them.

The selected metadata MUST declare the authentication method used
in `token_endpoint_auth_method` or
`token_endpoint_auth_methods_supported` (Section 12.1.4 of
{{OIDF-FEDERATION-CONNECT}}) and MUST list the request's grant type
in `grant_types` ({{Section 2 of RFC7591}}). Both declarations are
required even when a default exists.

**Client authentication.** The Resource Authorization Server MUST
verify client authentication with a key from the selected metadata's
JWK Set ({{federation-checks}}). Only two methods qualify. This
narrows Section 12.1.4 of {{OIDF-FEDERATION-CONNECT}}, under which a
server should accept any mutually supported method.

- JWT client authentication ({{Sections 2.2 and 3 of RFC7523}},
  updated by {{Section 4 of RFC10070}}). The signed JWT's sole
  audience is the Resource Authorization Server's issuer identifier,
  as a string or a single-element array.
- Self-signed certificate mutual TLS ({{Section 2.2 of RFC8705}}).
  Match the presented certificate to the first certificate in the
  key's `x5c` array without certificate chain validation.

These are the methods used for Pushed Authorization Requests in
Section 12.1.1.2 of {{OIDF-FEDERATION-CONNECT}}. Here, the Resource
Authorization Server need not be a federation Entity. A missing,
unreachable, or unverifiable key set yields Indeterminate. Cache the
client's key set no longer than the chain ({{federation-lookup-states}}).

The server MUST NOT rely on this method to accept an assertion
unless client authentication verifies under a permitted key. A key
known only through local registration or a Client ID Metadata
Document {{I-D.ietf-oauth-client-id-metadata-document}} cannot
satisfy this method.

**Errors.** After policy validation ({{client-recognition-processing}}),
use the first applicable row, regardless of detection order.
Authentication here requires a key permitted by this method.
{{Section 5.2 of RFC6749}} defines the client errors.

| Failure | Error |
|-|-|
| Client authentication is missing, the identifier or Entity Type check fails, or the client's chain lookup is Negative or Indeterminate | `invalid_client` |
| The authentication method is prohibited or undeclared, the key set is unavailable or invalid, or authentication fails under the permitted keys | `invalid_client` |
| For an authenticated client, a Trust Mark requirement is unmet, Trust Mark evaluation is Indeterminate, or the metadata omits the requested grant type | `unauthorized_client` |
| The ID-JAG's `client_id` names a different client (Section 4.4.1 of {{ID-JAG}}) | `invalid_grant` |
| The assertion or an issuer method otherwise fails | As specified in Section 5.2 of {{TRUST-FRAMEWORK}} |

**Lookup limits.** An unauthenticated request can trigger chain
resolution by naming an `https` client identifier. Before client
authentication, the server MUST limit the number of `authority_hints`
it follows and MUST apply a global rate limit to chain resolution
for unauthenticated requests (Section 18.1 of {{OIDF-FEDERATION}}).
{{operational}} covers per-client limits and key rotation.

# Operational Considerations {#operational}

Before authenticating a client under `openid_federation_client`,
the Resource Authorization Server SHOULD cache Negative and
Indeterminate results per `client_id` for a bounded period and
SHOULD rate-limit chain resolution per `client_id`.

To accommodate key rotation, if a client assertion names a `kid`
missing from the cached key set, the server MAY fetch the set once
more before rejecting the request. Rate-limit this fetch per client.

# Security Considerations

The security considerations of {{TRUST-FRAMEWORK}} and
{{OIDF-FEDERATION}} apply.

## Trust Anchor Key Rollover {#trust-anchor-rollover}

A compromised trust anchor key can introduce a replacement
immediately. The rollover procedure in Section 11.2 of
{{OIDF-FEDERATION}} has no mandatory hold-down period. Routine
rollover alone cannot recover from such a compromise (Section 7.3
of {{TRUST-FRAMEWORK}}).

Resource Authorization Servers SHOULD obtain trust anchor keys
through an independent channel when the Federation Operator
provides one (Section 11.3 of {{OIDF-FEDERATION}}).

## Key Substitution by a Superior {#superior-key-substitution}

An Immediate Superior can supply a leaf's metadata (Section 3.1.1
of {{OIDF-FEDERATION}}). A compromised intermediate or trust anchor
can therefore substitute keys and impersonate an issuer or client
beneath it. If a domain already authorizes the issuer, both issuer
authentication and namespace authorization can succeed despite the
substitution (Section 7.4 of {{TRUST-FRAMEWORK}}).

A Superior restricting an issuer's key source needs to constrain
both `openid_provider` and `oauth_authorization_server` metadata.
Otherwise the leaf can supply an unconstrained source through the
other type ({{trust-method-openid-federation}}).

## Client Recognition {#client-recognition-security}

Using the authenticated client prevents a Grant Issuer from
selecting the client through an assertion claim. Using federation
keys prevents a client registered under the same identifier with
different keys from impersonating the federation Entity. The
policy selection rules in {{client-recognition-processing}} keep
such a registration from bypassing the federation check.

For client methods that let a client opt in by publishing evidence,
such as a DNS record, absence of published evidence is Negative.
When the policy requires client recognition, the client then needs
to satisfy another listed client method. Local policy cannot waive
the category (Section 3.2.1 of {{TRUST-FRAMEWORK}}).

# Privacy Considerations

The privacy considerations of {{TRUST-FRAMEWORK}} and
{{OIDF-FEDERATION}} apply.

# IANA Considerations

## JWT Grant Trust Method Categories Registration {#iana-category}

IANA is requested to register the following entry in the JWT Grant
Trust Method Categories registry (Section 10.2 of
{{TRUST-FRAMEWORK}}).

Category Name:
: `client_recognition`

Description:
: Establishes that a trusted authority recognizes the client
  presenting the assertion.

Change Controller:
: IETF

Specification Document:
: {{client-recognition-category}} of this document

## JWT Grant Trust Methods Registrations {#iana-methods}

IANA is requested to register two entries in the JWT Grant Trust
Methods registry (Section 10.3 of {{TRUST-FRAMEWORK}}).

| Identifier | Category | Reference |
|-|-|-|
| `openid_federation` | `issuer_authentication` | {{trust-method-openid-federation}} |
| `openid_federation_client` | `client_recognition` | {{trust-method-openid-federation-client}} |

Both entries have the following fields.

Parameters:
: `trust_anchors` (REQUIRED array of strings) and `trust_marks`
  (OPTIONAL array of objects), defined in {{federation-members}}

Change Controller:
: IETF

## Grant Issuer Trust Policy Members Registration {#iana-member}

IANA is requested to register the following entry in the Grant
Issuer Trust Policy Members registry (Section 10.4 of
{{TRUST-FRAMEWORK}}).

Member Name:
: `client_trust_methods`

Member Description:
: Trust Methods required of the client presenting an assertion

Decision-Affecting:
: Yes

Change Controller:
: IETF

Specification Document:
: {{client-trust-methods}} of this document

--- back

# OpenID Federation Walkthrough {#example-federation-walkthrough}

This non-normative example adds a Trust Mark requirement to the
policy in Section 1.1 of {{TRUST-FRAMEWORK}}. The Resource
Authorization Server requires both federation membership and
domain authorization for `alice@example.com`.

~~~ json
{
  "resource_authorization_server": "https://api.resource.example",
  "authorization_grant_profiles_supported": [
    "urn:ietf:params:oauth:grant-profile:id-jag"
  ],
  "subject_identifier_formats_supported": ["email"],
  "issuer_trust_methods": [
    {
      "method": "openid_federation",
      "trust_anchors": ["https://federation.example.org"],
      "trust_marks": [{
        "trust_mark_type": "https://federation.example.org/tm/loa3",
        "issuer": "https://federation.example.org"
      }]
    },
    { "method": "domain_authorized_issuer" }
  ]
}
~~~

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
({{federation-chain-requirements}}).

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

## Trust Mark Requirement Without an Issuer

Suppose the same policy omits `issuer` from its Trust Mark
requirement.

~~~ json
{
  "method": "openid_federation",
  "trust_anchors": ["https://federation.example.org"],
  "trust_marks": [
    { "trust_mark_type": "https://federation.example.org/tm/loa3" }
  ]
}
~~~

The trust anchor publishes this claim in its Entity Configuration.

~~~ json
{
  "trust_mark_issuers": {
    "https://federation.example.org/tm/loa3": [
      "https://federation.example.org",
      "https://assurance.example.net"
    ]
  }
}
~~~

The leaf's Trust Mark qualifies because its `iss` appears in the
array. A valid mark of that type from `https://assurance.example.net`
also qualifies if its issuer's chain reaches the same anchor. A
missing or empty array for this type would fail the requirement
({{federation-members}}).

# Client Recognition Walkthrough {#example-client-recognition}

In this non-normative example, the agent platform
`https://agent.example` presents an ID-JAG for `alice@example.com`
from `https://idp.example.com`. The ID-JAG's `client_id` is
`https://agent.example`. The platform has never contacted the
Resource Authorization Server.

**Trust Policy.** The server requires all three categories.

~~~ json
{
  "resource_authorization_server": "https://api.saas.example",
  "authorization_grant_profiles_supported": [
    "urn:ietf:params:oauth:grant-profile:id-jag"
  ],
  "issuer_trust_methods": [
    {
      "method": "openid_federation",
      "trust_anchors": ["https://federation.example.org"]
    },
    { "method": "domain_authorized_issuer" }
  ],
  "client_trust_methods": [
    {
      "method": "openid_federation_client",
      "trust_anchors": ["https://federation.example.org"]
    }
  ],
  "crit": ["client_trust_methods"]
}
~~~

**Client metadata.** The following excerpt comes from
`https://agent.example/.well-known/openid-federation`.

~~~ json
{
  "iss": "https://agent.example",
  "sub": "https://agent.example",
  "metadata": {
    "oauth_client": {
      "grant_types": ["urn:ietf:params:oauth:grant-type:jwt-bearer"],
      "token_endpoint_auth_method": "private_key_jwt",
      "jwks_uri": "https://agent.example/jwks.json"
    }
  },
  "authority_hints": ["https://federation.example.org"]
}
~~~

**First contact.** The platform sends a token request. The JWTs
are abbreviated and line breaks in the body are for display only.

~~~ http
POST /token HTTP/1.1
Host: api.saas.example
Content-Type: application/x-www-form-urlencoded

grant_type=urn:ietf:params:oauth:grant-type:jwt-bearer
&assertion=eyJ0eXAiOiJvYXV0aC1pZC1qYWcrand0Ii...
&client_id=https%3A%2F%2Fagent.example
&client_assertion_type=
urn:ietf:params:oauth:client-assertion-type:jwt-bearer
&client_assertion=eyJhbGciOiJFUzI1NiIsImtpZCI6...
~~~

The client assertion has `typ` set to `client-authentication+jwt`
({{Section 4 of RFC10070}}) and the following claims.

~~~ json
{
  "iss": "https://agent.example",
  "sub": "https://agent.example",
  "aud": "https://api.saas.example",
  "exp": 1793880000,
  "jti": "c1f0..."
}
~~~

**Processing.** The Resource Authorization Server follows
{{client-recognition-processing}}.

1. Select and validate the default policy because it lists
   `openid_federation_client` and the `client_id` is an `https` URL.
2. Validate the client's chain to `https://federation.example.org`.
   Use the `oauth_client` metadata to confirm `private_key_jwt`
   and obtain the JWK Set. Verify the client assertion, including
   its signature and sole audience `https://api.saas.example`.
3. Recognize the authenticated client. Its metadata lists the
   JWT bearer grant and the policy requires no client Trust Marks.
4. Validate the ID-JAG, including its binding to the authenticated
   client. Authenticate `https://idp.example.com` through federation
   and check its authority for `example.com` under {{DAI}}. If
   the remaining access checks pass, issue an access token.

**Error precedence.** Suppose the policy also requires a client
Trust Mark. If the authenticated client lacks it and the ID-JAG
has expired, the server returns `unauthorized_client`. Recognition
fails before the server evaluates the ID-JAG
({{trust-method-openid-federation-client}}).

**Later requests.** The server evaluates each request even when
it reuses the chain and keys ({{federation-lookup-states}}).
A cached chain can delay detection of lost membership. A new
`kid` can trigger a rate-limited key refresh ({{operational}}).

**Registered clients.** In this deployment, confidential clients
with opaque identifiers receive a policy without
`client_trust_methods` when they authenticate against a local
registration. All other requests use the default policy above,
including those that merely name a registered client or use an
`https` identifier.

# Open Questions {#questions}
{: removeInRFC="true"}

Please discuss these questions on the OAuth mailing list
(oauth@ietf.org). Each question links to its GitHub issue.

## Client Recognition Beyond Federation
{: toc="exclude"}

Should the definitions of `client_recognition` and
`client_trust_methods` move to {{TRUST-FRAMEWORK}} so other methods
can use them without depending on federation?

What evidence could identify a client named by DNS, as in
{{I-D.shankarlingam-oauth-agent-dns-link}}, or a client whose
registered `client_id` differs from its federation Entity
Identifier ({{trust-method-openid-federation-client}})?
[Issue #47](https://github.com/mcguinness/draft-mcguinness-oauth-id-assertion-framework/issues/47)

## Issuer-Supplied Trust Chains
{: toc="exclude"}

Should the server ignore a `trust_chain` header in a grant or
validate the supplied chain with the same age limit as a chain
in a client assertion ({{trust-method-openid-federation-client}})?
[Issue #77](https://github.com/mcguinness/draft-mcguinness-oauth-id-assertion-framework/issues/77)

## Trust Mark Revocation
{: toc="exclude"}

When revalidating a chain, should the server check a Trust Mark
Issuer's published status endpoint even for a Trust Mark with an
`exp` claim ({{federation-lookup-states}})?
[Issue #78](https://github.com/mcguinness/draft-mcguinness-oauth-id-assertion-framework/issues/78)

# Document History

This non-normative appendix will be removed before publication.
Numbers in parentheses refer to issues and pull requests in the
[shared tracker](https://github.com/mcguinness/draft-mcguinness-oauth-id-assertion-framework/issues).

-00

  * Initial version, split from {{TRUST-FRAMEWORK}} (#38), with the
    OpenID Federation methods and walkthrough, updated for OpenID
    Federation 1.1 (#20), and client recognition (#32).
