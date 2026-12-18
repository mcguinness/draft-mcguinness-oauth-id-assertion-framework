---
title: "OAuth Domain-Authorized Issuer Trust Method"
abbrev: "Domain-Authorized Issuer Trust Method"
docname: draft-mcguinness-oauth-domain-authorized-issuer-latest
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
  - issuer discovery
  - DNS authority

stand_alone: true
pi: [toc, sortrefs, symrefs]

author:
  -
    name: Karl McGuinness
    organization: Independent
    email: public@karlmcguinness.com

normative:
  RFC1035:
  RFC3339:
  RFC5234:
  RFC5891:
  RFC7405:
  RFC7515:
  RFC7519:
  RFC7638:
  RFC8725:
  RFC8414:
  RFC8126:
  RFC8552:
  RFC8553:
  RFC8615:
  RFC9493:
  RFC9111:
  RFC2308:
  RFC9864:
  RFC4033:
  RFC4035:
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
  RFC7033:
  RFC9989:
  RFC9990:
  RFC8461:
  RFC8659:
  RFC8785:
  RFC8914:
  OIDC-DISCOVERY:
    title: "OpenID Connect Discovery 1.0"
    target: https://openid.net/specs/openid-connect-discovery-1_0.html
  I-D.hardt-email-verification:
    title: "Email Verification Protocol"
    target: https://datatracker.ietf.org/doc/draft-hardt-email-verification/
    date: false
  I-D.sanz-openid-dns-discovery:
    title: "OpenID Connect DNS-based Discovery"
    target: https://datatracker.ietf.org/doc/draft-sanz-openid-dns-discovery/
    date: 2018-04-16
    author:
      - name: Vittorio Bertola
        ins: V. Bertola
      - name: Marcos Sanz
        ins: M. Sanz
  SHIBMD:
    title: "ShibMetaExt V1.0"
    target: https://shibboleth.atlassian.net/wiki/spaces/SC/pages/1843887946/ShibMetaExt+V1.0
    author:
      - org: Shibboleth Consortium
    date: false
  FASTFED:
    title: "FastFed Core 1.0"
    target: https://openid.net/specs/fastfed-core-1_0.html
    author:
      - org: OpenID Foundation
    date: false
  EDUGAIN:
    title: "What is eduGAIN"
    target: https://edugain.org/about-edugain/what-is-edugain/
    author:
      - org: GEANT
    date: false

---

--- abstract

This document defines the Domain-Authorized Issuer (DAI) Trust
Method, which extends the OAuth Trust Framework for JWT
Authorization Grants. A domain owner lists issuers in DNS or
publishes a DNS pointer to an Issuer Authorization Policy served
over HTTPS. A Resource
Authorization Server uses the policy to check whether an issuer
is authorized to assert identities in that domain.

--- middle

# Introduction

An identity provider can sign an assertion for `alice@example.com`
even if the owner of `example.com` has never authorized it, and
membership in a federation alone does not establish authority
over the domain.

The Domain-Authorized Issuer (DAI) Trust Method lets the owner
publish that decision once. For `alice@example.com`, the Resource
Authorization Server queries the TXT records at
`_oauth-issuer-policy.example.com`, which list issuers or point
to an HTTPS document that can restrict authorization by tenant,
identifier format, or time interval.

Both lookup modes require a DNS record, and a Resource
Authorization Server that accepts policies only from a dedicated
HTTPS host uses the record to confirm the owner's opt-in
({{https-only-lookup}}).

Deploying DAI delegates the choice of issuers to the parties that
control the Subject Authority's DNS records and policy host and,
for a zone not signed with DNSSEC, to anyone who can alter the DNS
answers a Resource Authorization Server receives. Each
Resource Authorization Server decides whether that delegation is
acceptable for its deployment, for example by also requiring
federation membership (Section 3.2 of {{TRUST-FRAMEWORK}}).

## Relationships {#relationships}

DAI implements the `subject_namespace_authorization` category of
{{TRUST-FRAMEWORK}}. For an Identity Assertion JWT Authorization
Grant (ID-JAG) {{ID-JAG}}, the framework determines the Subject
Authority and governs token processing. DAI defines how to publish
({{publication-profiles}}), retrieve ({{dii-lookup}}), and apply
({{dii-verification}}) that authority's policy.

The Subject Authority lists each issuer directly (Section 7.4 of
{{TRUST-FRAMEWORK}}), so DAI works with or without a federation.
{{dns-authority-patterns}} compares other uses of DNS for
authorization.

## Conventions

{::boilerplate bcp14-tagged}

# Terminology

This document uses the terms in Section 2 of {{TRUST-FRAMEWORK}}
and Subject Identifier formats from {{RFC9493}}.

Publisher:
: The Subject Authority or a policy host publishing on its behalf.

In the procedures below, `A` denotes the Subject Authority
identifier, and in a DNS name or URL, the domain in A-label form
replaces `{A}`.

# Trust Method and Lookup Modes {#trust-methods}

A Trust Policy selects DAI with one Trust Method object. Its
optional `lookup` member chooses between two lookup modes.

## domain_authorized_issuer {#trust-method-domain-authorized-issuer}

The `domain_authorized_issuer` method authorizes the Grant Issuer
when the Subject Authority's policy contains a matching entry
({{dii-verification}}). Omitting `lookup` selects canonical lookup
({{dii-lookup}}). The method accepts every registered extraction
procedure whose Subject Authority Form is a DNS domain (Section 10.5
of {{TRUST-FRAMEWORK}}), including the procedure for `email`.

~~~ json
{
  "method": "domain_authorized_issuer"
}
~~~

## HTTPS-Only Deployment Variant {#trust-method-https-authorized-issuer}

The OPTIONAL `lookup` member, when present, MUST be the string
`https_only`, which selects the dedicated host for the same method.

~~~ json
{
  "method": "domain_authorized_issuer",
  "lookup": "https_only"
}
~~~

{{https-only-lookup}} specifies the lookup in this mode.

## Choosing the Lookup Mode {#combining-dai-methods}

Canonical lookup accepts both inline issuers and DNS-selected
policy locations, while HTTPS-only lookup restricts retrieval to
the dedicated host ({{https-only-trust-model}}).

A Trust Policy lists at most one namespace method (Section 3.1 of
{{TRUST-FRAMEWORK}}). The Resource Authorization Server MUST NOT
try the other lookup mode if the selected mode fails or evaluate
both as alternatives for the same assertion.

# Issuer Authorization Policy Document {#dii-document}

An Issuer Authorization Policy lists the Grant Issuers that
a Subject Authority authorizes for its namespace. The HTTPS
representation is a JSON object, and {{dii-lookup}} maps inline
DNS records to the same model.

`subject_authority`
: REQUIRED. String identifying the Subject Authority. Publishers
  MUST use A-label form for DNS domains {{RFC5891}}.

`authorized_issuers`
: REQUIRED. Array of issuer objects. An empty array explicitly
  denies all issuers. Retrieval of a valid policy is Affirmative
  even when no issuer can match ({{dii-failures}}).

`last_updated`
: OPTIONAL. Publication time in {{RFC3339}} date-time format.
  This member does not affect authorization, but a value that is not
  a date-time still makes the policy malformed.

`signed_policy`
: OPTIONAL. String containing a signed JWT ({{signed-policy}}). A
  consumer that does not process it checks only that it is a string.

`crit`
: OPTIONAL. Nonempty array of member names processed under
  Section 4.3 of {{TRUST-FRAMEWORK}}. Publishers using `crit`
  MUST include it in the outer document and, when `signed_policy`
  is present, include the same array in the JWT. The outer copy
  reaches consumers that do not process signatures.

Consumers MUST reject the whole policy as malformed if a required
member is missing, a recognized member has the wrong type or
violates a constraint, or a member name occurs twice in the policy
object, an issuer object, or a processed `signed_policy` payload.
Consumers MUST ignore unknown members unless named in `crit`.
{{signed-policy}} specifies when to process the JWT. Date-time
members use the `date-time` production of
{{Section 5.6 of RFC3339}}, which permits a lowercase `t` and `z`.

Each object in `authorized_issuers` describes one authorization,
and {{dii-verification}} applies all constraints within a single
entry.

`issuer`
: REQUIRED. String containing a valid issuer identifier for the
  grant profile. OAuth issuer identifiers follow
  {{Section 2 of RFC8414}}. They are absolute HTTPS URLs with no
  query or fragment, and a path is allowed.

`tenant`
: OPTIONAL. Nonempty string identifying the issuer's tenant
  (Section 6.1 of {{ID-JAG}}). Omission matches only an assertion
  without a `tenant` claim. Use one entry per issuer and tenant pair.

`subject_identifier_formats`
: OPTIONAL. Nonempty array of strings naming Subject Identifier
  formats. Omission permits only `email`. Any other format,
  including one registered later, needs an explicit listing.

`valid_from`
: OPTIONAL. Inclusive start time in {{RFC3339}} date-time format.

`valid_until`
: OPTIONAL. Exclusive end time in {{RFC3339}} date-time format.
  If both bounds are present, a `valid_from` that is not earlier
  than `valid_until` makes the policy malformed.

In this example the first issuer's authorization expires at the
start of 2027, and the second issuer can act only for one tenant.

~~~ json
{
  "subject_authority": "example.com",
  "authorized_issuers": [
    {
      "issuer": "https://idp.example.com",
      "subject_identifier_formats": ["email"],
      "valid_until": "2027-01-01T00:00:00Z"
    },
    {
      "issuer": "https://accounts.shared.example",
      "tenant": "example.com",
      "subject_identifier_formats": ["email"]
    }
  ],
  "last_updated": "2026-05-01T00:00:00Z"
}
~~~

## Signed Policy {#signed-policy}

A `signed_policy` protects the members it carries as claims, but
the outer document still contains `subject_authority` and
`authorized_issuers`. A consumer that processes the JWT requires it
to carry every decision-affecting member the consumer uses
(Section 2 of {{TRUST-FRAMEWORK}}), so a processed signature always
covers the full decision.

### When to Verify {#when-to-verify}

A consumer MUST establish the verification key independently of
the channel that delivered the policy, using either a `key=` pin
({{dii-dns-record}}) or a key configured out of band for the
Subject Authority.

| Case | Consumer behavior |
|-|-|
| `key=` is published, `signed_policy` is listed in `crit`, or local policy requires object-level integrity | Require a JWT and an acceptable key, verify the JWT, and require full coverage ({{policy-integrity}}) |
| Otherwise, a JWT is supplied and the consumer has an acceptable key | Verify the JWT and require full coverage |
| Otherwise | Ignore any JWT and evaluate the unsigned members, with no protection against tampering or replay by the policy host |

A publisher listing `signed_policy` in `crit` SHOULD also publish
`key=`.

Consumers MUST reject the policy as malformed if required
verification is unavailable or a required signature is missing.
When processing a JWT, consumers MUST reject the policy as
malformed if the key is unacceptable, the signature is invalid,
or any required check below fails ({{dii-failures}}).

### Signature and Claims {#policy-claims}

The `signed_policy` value is a JWT {{RFC7519}} in JWS Compact
Serialization {{RFC7515}} subject to {{RFC8725}}. The signer
MUST use an asymmetric signature and set the `typ` header
parameter to `issuer-authorization-policy+jwt`
({{Section 3.11 of RFC8725}}). Consumers MUST reject the policy as
malformed if `typ`, compared as specified in
{{Section 4.1.9 of RFC7515}}, is not `issuer-authorization-policy+jwt`
or `alg` is not an asymmetric signature algorithm. Implementations
MUST support ES256 and SHOULD support Ed25519 {{RFC9864}} and
ES384. They MAY
support RS256 with keys of at least 2048 bits. The header SHOULD
include `kid`.
The payload SHOULD NOT contain a nested `signed_policy`.

The JWT MUST contain `subject_authority`, `iss`, `iat`, and `exp`.
The `iss` claim identifies the party attesting to the policy.
Consumers MUST verify the signature and bind that party to the
Subject Authority as follows.

- With `key=`, verification under a pinned key establishes the
  binding, and no further constraint on `iss` applies.
- Otherwise, require `iss` to equal `subject_authority` or identify
  a signer that local policy establishes as controlled by the
  Subject Authority.

Consumers MUST NOT infer signing authority from the signer's
presence in `authorized_issuers` alone.

### Replay Protection {#policy-replay}

For each Subject Authority, signers MUST give each new
`signed_policy` an `iat` later than that of every previous policy,
including across signing key changes.

Consumers processing a signed policy, including a cached one
during stale use, MUST reject it if it has expired, if `iat` is
later than the current time plus their clock-skew allowance, if
`exp` is not later than `iat`, or if `exp` exceeds `iat` by more
than 24 hours. Any clock-skew allowance for `iat` or `exp` is at
most five minutes.

For each Subject Authority, consumers MUST retain the highest
accepted `iat` until 24 hours after that value plus any clock-skew
allowance applied to `exp`. Until then, they MUST reject any
earlier `iat`, even after evicting the policy. Retaining the
value only until that JWT expires would allow replay of an
older, longer-lived policy.

### Combining Signed and Unsigned Members {#policy-integrity}

When processing a JWT, consumers MUST use the signed values and
reject any conflict with the outer document. Compare parsed JSON
values, ignoring object member order and insignificant whitespace
but not array order (see {{RFC8785}}).

A processed JWT carries the whole decision. Consumers MUST verify
it before acting on the policy and MUST NOT use unsigned
decision-affecting members. A recognized decision-affecting member
needed for evaluation that the JWT omits, including an outer `crit`
with no signed counterpart, makes the policy malformed. Consumers
apply the signed `crit` even if the outer copy was removed. The JWT
can omit members that do not affect the decision, such as
`last_updated`, and their outer values are validated as
{{dii-document}} specifies.

# Publication

## Publication Channels {#publication-profiles}

The Subject Authority publishes one or more TXT records at
`_oauth-issuer-policy.{A}`, and a pointer to the default URL also
enables HTTPS-only lookup.

| Publication | DNS directive | Policy |
|-|-|-|
| Inline | `issuer=` | DNS lists issuers for `email` assertions without a tenant claim. |
| Pointer | `uri=` | An HTTPS document can restrict each issuer by tenant, format, and time. |
| Dedicated host | `uri=` equal to the default URL | Both lookup modes retrieve the same HTTPS document. |

To publish an issuer identifier containing a semicolon, use the
HTTPS form because a semicolon terminates a DNS directive.

## Dedicated Policy Host {#dedicated-policy-host}

To opt in to HTTPS-only lookup, publish a record whose `uri=`
matches, octet for octet, the default URL in {{dii-https-url}}
constructed from the lowercase A-label form of `{A}`.
Neither provisioning the host alone nor publishing a different
pointer or an inline record opts in.

A Subject Authority that lets others claim subdomains SHOULD
reserve `oauth-issuer-policy` ({{Section 10.3 of RFC8461}}).
It can delegate this host to a provider without giving the provider
control of its web origin, and pinning a key limits the provider's
authority ({{third-party-policy-hosts}}).

## DNS Record {#dii-dns-record}

Form the lookup name by converting the domain to A-labels under
Section 4.5.1 of {{TRUST-FRAMEWORK}} before prepending
`_oauth-issuer-policy.`. Exclude the DNS root label and trailing
dot from `A`.

Concatenate each TXT record's strings {{RFC1035}} without a
separator. Whitespace means space or horizontal tab. A record is
*recognized* if, after optional whitespace, it begins with the
case-sensitive token `v=oauth-issuer-policy1` followed by end of
record, whitespace, or `;`.
Consumers MUST ignore other records, including unknown versions.
Subject Authorities MUST publish at most one version at a time.

Recognition precedes validation: `v=oauth-issuer-policy1 issuer=x`,
for example, is recognized but malformed. After the authority check
in {{dii-lookup}}, each remaining record MUST match the following
ABNF ({{RFC5234}}, {{RFC7405}}), which excludes non-ASCII octets,
empty directives, and whitespace inside names or values.

~~~ abnf
record        = OWS version OWS *( ";" directive ) [ ";" OWS ]
version       = %s"v=oauth-issuer-policy1"
directive     = OWS name "=" value OWS
name          = 1*( ALPHA / DIGIT / "_" / "-" )
value         = *vchar-no-semi
vchar-no-semi = %x21-3A / %x3C-7E   ; VCHAR (%x21-7E) minus ";"
OWS           = *( SP / HTAB )
~~~

Compare directive names without regard to ASCII case. Split at
the first `=` and preserve the case-sensitive value, including any
subsequent `=`. Consumers MUST ignore unknown directives that
conform to the grammar. A repeated `v=` is malformed.

`authority=A`
: REQUIRED exactly once. The Subject Authority in A-label form
  {{RFC5891}}. Compare using case-insensitive ASCII comparison
  (Section 4.5.1 of {{TRUST-FRAMEWORK}}).

`uri=URL`
: OPTIONAL. HTTPS URL of the policy. The host can differ from `A`.
  Userinfo and fragments are prohibited.

`issuer=ISSUER_URL`
: OPTIONAL. Issuer identifier as defined in {{dii-document}}.
  It can occur multiple times within and across records.

`key=THUMBPRINT`
: OPTIONAL. SHA-256 JWK thumbprint {{RFC7638}} of the policy
  signing key, base64url-encoded without padding. In a record
  without `uri=`, it makes the response malformed. Two distinct
  thumbprints allow key rollover ({{operational}}).

Each record MUST contain at least one `uri=` or `issuer=`.
Across the records retained by {{dii-lookup}}, more than one
distinct `uri=` or more than two distinct `key=` values makes
the response malformed.

With `key=`, the consumer MUST require a `signed_policy` whose
JWS header includes the signing key in `jwk`
({{Section 4.1.3 of RFC7515}}). The consumer MUST verify that
the key's thumbprint equals one of the published values and that
the signature verifies with that key. Apply {{policy-integrity}}.
Any failure makes the policy malformed.

Each of the following records is valid on its own. The first lists
an issuer inline. The second points to the default URL and pins a
signing key; {{signed-policy-variant}} shows the policy it retrieves.

~~~
_oauth-issuer-policy.example.com. IN TXT ( "v=oauth-issuer-policy1;"
    "authority=example.com;issuer=https://idp.example.net" )

_oauth-issuer-policy.example.com. IN TXT ( "v=oauth-issuer-policy1;"
    "authority=example.com;"
    "uri=https://oauth-issuer-policy.example.com"
    "/.well-known/oauth-issuer-policy;"
    "key=edTtaRn0U9IUV_8JHoog9xXMF4W-462Fytjp7VGod4E" )
~~~

Each of the following recognized records, shown as its TXT
strings, makes the response malformed for the reason in the comment
before it.

~~~
; No authority=, and whitespace does not separate directives
"v=oauth-issuer-policy1 issuer=https://idp.example.net"

; key= in a record without uri=
"v=oauth-issuer-policy1;authority=example.com;"
"issuer=https://idp.example.net;"
"key=edTtaRn0U9IUV_8JHoog9xXMF4W-462Fytjp7VGod4E"

; uri= is not an HTTPS URL
"v=oauth-issuer-policy1;authority=example.com;"
"uri=http://policy.example/"

; Neither uri= nor issuer=
"v=oauth-issuer-policy1;authority=example.com"
~~~

## HTTPS Document URL {#dii-https-url}

The default URL uses the dedicated host and a well-known URI
{{RFC8615}}.

~~~
https://oauth-issuer-policy.{A}/.well-known/oauth-issuer-policy
~~~

For both the default URL and a pointer, consumers MUST use HTTPS
GET with TLS server authentication and MUST NOT follow redirects.
All fetches follow Section 5.3 of {{TRUST-FRAMEWORK}}.

Publishers MUST serve the policy as `application/json`. Consumers
MUST require status 200 and that media type or a type with the
`+json` suffix, ignoring media type parameters. The sole exception
is a 304 meeting {{conditional-revalidation}}.

## HTTPS Policy Document Contract {#https-policy-document-contract}

Consumers MUST validate the complete JSON object under
{{dii-document}}, so a single malformed entry invalidates the
policy.

Publishers MUST limit documents to 64 KiB and 100 issuer entries.
Consumers MUST support at least those limits and MAY reject larger
policies. They SHOULD bound JSON nesting depth.

# Lookup Procedure {#dii-lookup}

The Resource Authorization Server performs steps 1 and 2 once
in either lookup mode. Canonical lookup continues with steps 3
and 4, and HTTPS-only lookup uses
{{https-only-lookup}} in their place.

1. Query TXT records at `_oauth-issuer-policy.{A}` and identify the
   recognized records ({{dii-dns-record}}). Classify only a complete
   answer that has passed the DNSSEC validation in
   {{dns-integrity-and-compromise}}.

   - NXDOMAIN, or NOERROR with no recognized records, including an
     empty answer: the result is Negative.
   - NOERROR with at least one recognized record: continue with
     step 2.
   - Any other outcome, including SERVFAIL, REFUSED, timeout, an
     answer still truncated or otherwise incomplete after the
     resolver's retries, an unavailable resolution path, or an
     answer that does not validate as Secure or Insecure: the
     result is Indeterminate.

   In the Negative and Indeterminate cases, consumers MUST NOT fetch
   over HTTPS. Stop and apply {{dii-failures}}.

2. Split each recognized record at `;` and check `authority=`
   before validating other directives. A missing or repeated
   `authority=` makes the response malformed. Discard records
   whose authority differs from `A` (Section 4.5 of
   {{TRUST-FRAMEWORK}}) without further validation. If none
   remain, the response is malformed.

   Validate all remaining records under {{dii-dns-record}},
   including the limits on distinct pointers and keys. Any
   violation makes the response malformed. A malformed response
   is Indeterminate: stop and apply {{dii-failures}}.

3. If any validated record contains `uri=`, fetch the policy
   ({{dii-https-url}}) and apply any `key=` requirements. Step 2
   checks the syntax of all `issuer=` values, but none can
   authorize an issuer in this case, even if retrieval fails.
   This ends the lookup.

4. Otherwise, construct a virtual policy with `subject_authority`
   equal to `A` and one entry in `authorized_issuers` for each
   distinct `issuer=` value. Each entry contains only `issuer`.
   Apply the same verification rules as for HTTPS.

## HTTPS-Only Lookup {#https-only-lookup}

After steps 1 and 2 of {{dii-lookup}}, the Resource Authorization
Server MUST apply these rules to the validated records.

1. Check for the exact opt-in in {{dedicated-policy-host}}. If
   no remaining record contains the default `uri=`, the result is
   Negative and the lookup stops without an HTTPS fetch: the
   Subject Authority has not opted in to this mode.
2. Fetch the policy at the independently constructed default URL
   ({{dii-https-url}}) and enforce any `key=` directives. Failure
   to resolve the dedicated host is Indeterminate.

The Resource Authorization Server MUST NOT use the TXT records
to supply issuers or select a host or path in this mode. The same
policy validation and issuer checks apply ({{dii-verification}}).

## Failure Handling {#dii-failures}

The lookup ends in one of the three states of Section 3.4 of
{{TRUST-FRAMEWORK}}. Recognized DNS records alone do not make it
Affirmative.

| Lookup outcome | State | Effect on evaluation |
|-|-|-|
| Valid inline or HTTPS policy for `A` with a matching entry | Affirmative | Method satisfied |
| Valid policy for `A` with no matching entry, including an empty `authorized_issuers` | Affirmative | Reject |
| The TXT query at `_oauth-issuer-policy.{A}` returns NXDOMAIN, or NOERROR with no recognized records; under HTTPS-only lookup, also valid records without the default pointer | Negative | Reject |
| Failed retrieval after a pointer change or with `key=` requirements the cached policy does not meet | Indeterminate | Discard the cached policy and reject ({{cache-replacement}}) |
| Any other failure, including failure to resolve or reach the policy host | Indeterminate | Reject unless {{dii-caching}} permits cached evidence |

A valid 304 retains the cached policy's state
({{conditional-revalidation}}). Consumers MUST classify every
outcome not listed as Affirmative or Negative as Indeterminate.
This includes failed or malformed DNS responses, failure to reach
or authenticate the policy host, an unacceptable HTTP response, an
oversized or malformed document, an authority mismatch, or failed
signature checks. Once DNS names a host, even NXDOMAIN for that
host or HTTP 404 or 410 is Indeterminate.

Consumers MUST NOT fall back to another channel or evidence source
(Section 3.3 of {{TRUST-FRAMEWORK}}). Neither Negative nor
Indeterminate satisfies the method (Section 3.4.2 of
{{TRUST-FRAMEWORK}}), and {{dii-caching}} limits any use of
previously cached Affirmative evidence.

# Verification {#dii-verification}

To evaluate `domain_authorized_issuer`, the Resource Authorization
Server MUST perform the following steps.

1. Use `A` determined under Section 4.5 of {{TRUST-FRAMEWORK}}.
   If no authority can be determined, reject the assertion in
   step 3 of Section 5.2 of {{TRUST-FRAMEWORK}}.

2. Retrieve the policy using the configured lookup mode
   ({{combining-dai-methods}}), subject to {{dii-caching}}.

3. Compare `subject_authority` with `A` under Section 4.5 of
   {{TRUST-FRAMEWORK}}. A mismatch makes the policy malformed
   ({{dii-failures}}). A virtual policy matches by construction.

4. Require at least one entry in `authorized_issuers` to pass all
   four checks. Entries are independent and unordered.

   a. Compare `issuer` with `iss` by exact, case-sensitive string
      equality without normalization, so `https://a` and
      `https://a/` differ.

   b. Require `tenant` to be absent from both the entry and the
      assertion, or present in both with identical case-sensitive
      values. The latter case requires a grant profile that attests
      the top-level `tenant` claim. Consumers MUST NOT compare
      tenants across issuers.

   c. Require `subject_identifier_formats` to list the assertion's
      Subject Identifier format or, if the member is absent, require
      that format to be `email`.

   d. Apply each time bound that is present. Reject an entry before
      `valid_from`, except that consumers MAY allow up to five
      minutes of clock skew at that bound. They MUST NOT accept
      an entry at or after `valid_until`, even with clock skew.

A valid policy with a matching entry satisfies the method.
Otherwise the Resource Authorization Server rejects the assertion
with the error specified in Section 5.2 of {{TRUST-FRAMEWORK}}.

For example, two entries for one issuer can authorize different
tenants, but an assertion for one tenant cannot use the format or
time window of the other tenant's entry.

# Caching {#dii-caching}

Consumers MUST use a cached policy or lookup result only when it
satisfies the lookup mode and verification requirements of the
current request. For example, a policy cached under canonical
lookup does not satisfy HTTPS-only lookup, and an unsigned policy
does not satisfy a request whose local policy requires object-level
integrity. How a consumer partitions its cache is an implementation
choice.

## Freshness {#freshness}

Consumers MUST limit freshness to the following lifetimes, subject
to the caps and minimum below.

| Representation | Freshness lifetime |
|-|-|
| Inline | Minimum TTL of the records forming the policy |
| HTTPS, either mode | Shorter of the pointer or opt-in TTL and the document's HTTP freshness lifetime |

If {{Section 4.2.1 of RFC9111}} yields no explicit HTTP lifetime,
the local default MUST NOT exceed one hour. To reduce timing
disclosure ({{privacy}}), consumers MAY apply a minimum freshness
lifetime of up to five minutes even when DNS or HTTP specifies less.

Consumers compute the age and HTTP freshness of an HTTPS policy as
a private cache under {{RFC9111}}, including the `Age` header
field, and honor its
cache directives. Consumers MUST NOT store a response marked
`no-store`. For a response marked `no-cache` or `must-revalidate`,
they MUST NOT apply the minimum freshness lifetime above or the
stale use in {{cache-replacement}}.

Consumers MUST NOT treat a DNS result that validated as Insecure
as fresh for more than one hour.
Subject Authorities SHOULD publish DNS records and HTTPS policies
with lifetimes of at most one hour, shorter during revocation.

Consumers MUST cap the age of any cached policy at 24 hours or
less, regardless of TTL, HTTP freshness, or revalidation. This age
runs from the last full retrieval, and a 304 does not reset it.
Beyond that limit consumers MUST discard the entry and fetch
unconditionally. The expiry and replay rules in {{policy-replay}}
apply throughout.

## Conditional Revalidation {#conditional-revalidation}

For a cached policy, consumers SHOULD use conditional requests
({{Section 4.3.1 of RFC9111}}). Store the `uri=` and `key=` values
used to retrieve and verify it. A consumer MUST NOT renew a policy
on a 304 unless the current record has the same values, the policy
is within the absolute age limit ({{freshness}}), and any
`signed_policy` the consumer processes has not expired. Otherwise
fetch unconditionally.

A valid 304 renews freshness ({{Section 4.3.4 of RFC9111}}) while
preserving the lookup state and the original age of the cache entry.

## Replacing and Reusing a Policy {#cache-replacement}

An Affirmative or Negative live result, including an explicit
denial, replaces the cached entry, or removes it if the result is
not stored ({{freshness}}). Under HTTPS-only lookup, a valid DNS
response without the default pointer is Negative
({{https-only-lookup}}) and so replaces the cached entry. A
malformed response is Indeterminate and withdraws nothing.

A valid DNS response with recognized records also ends a cached
policy's use if its `uri=` differs from the one used to retrieve
that policy ({{conditional-revalidation}}), if it carries a `uri=`
and the policy was built from inline records, or if it carries `key=`
values and the policy does not meet the `key=` requirements of
{{dii-dns-record}}. The consumer MUST discard such a policy, even if
retrieval fails.

When DNS or the policy host fails or returns an unusable response,
a consumer MAY use a cached Affirmative policy for up to one hour
after freshness ends, within the absolute age limit. Stale use is
not available when the Indeterminate result comes from:

- a local limit, such as the fetch budget (Section 5.3 of
  {{TRUST-FRAMEWORK}}) or a rate limit ({{dos-ssrf}});
- failed signature checks ({{when-to-verify}}) or failed DNSSEC
  validation, including a SERVFAIL from a validating resolver,
  which does not distinguish a validation failure from other
  failures ({{Section 1 of RFC8914}}); or
- a DNS response that, as described above, discards the cached
  policy.

Repeated failures cannot extend this interval (Section 3.4.2 of
{{TRUST-FRAMEWORK}}).

## Other Lookup Results {#cache-results}

Consumers SHOULD cache Negative results to limit lookup work, but
MUST NOT exceed the shorter of one hour and the DNS answer's
lifetime. Use the negative TTL from {{RFC2308}} for NXDOMAIN or
NODATA and the remaining TXT record set TTL for an answer with no
recognized records or, under HTTPS-only lookup, no default pointer.
Five minutes or the remaining lifetime, if
shorter, is RECOMMENDED. The same cap SHOULD apply to an explicit
denial so that a new authorization takes effect promptly.

Consumers MAY briefly cache Indeterminate results to limit retries.
At most five minutes is RECOMMENDED. A cached failure MUST NOT
serve as a policy.

## Withdrawal Latency {#withdrawal-latency}

An issuer can remain authorized for the sum of the propagation
time to authoritative servers, upstream DNS and HTTP cache lifetimes,
and the consumer's freshness and stale-use intervals. A recursive
resolver can use the full advertised TTL ({{Section 4.1.3 of RFC1035}})
regardless of local caps. A policy host can also replay an unexpired
signed policy to a consumer that has not accepted a newer one
({{policy-replay}}).

# Security Considerations {#dii-security}

## Namespace Authority Bootstrap

DAI relies on control of the registrable domain (Section 4.5.3
of {{TRUST-FRAMEWORK}}), so a domain takeover or compromised
registrar account can change who may assert identities. Verifying
a legal entity's identity requires separate evidence.

An operator that controls DNS can also change mail routing and
receive account recovery messages. Even where account recovery
requires stronger evidence, DAI makes DNS control relevant to
sign-in, with an impact that depends on the other checks the
Resource Authorization Server requires.

## Transport Integrity {#transport-integrity}

Inline publication relies on DNS, while for a pointer DNS selects
the policy host and TLS authenticates that host ({{dii-https-url}}).
Publishers can use CAA {{RFC8659}} and Certificate Transparency
monitoring to reduce the risk of certificate misissuance.

## HTTPS-Only Authority Trust Model {#https-only-trust-model}

With HTTPS-only lookup, changing a TXT record alone can create or
withdraw the opt-in or disrupt key verification, but it cannot
select a different host or supply authorized issuers.

Control of the dedicated host still matters: an unclaimed subdomain
can expose an opted-in domain to takeover ({{dedicated-policy-host}}).
False DNS resolution combined with a fraudulent TLS certificate
can substitute a policy. The host operator controls policy content
unless the consumer requires independent integrity protection
({{third-party-policy-hosts}}).

## DNS Integrity and Compromise {#dns-integrity-and-compromise}

An altered DNS response can add an inline issuer, replace a pointer
and its key pin, or delay withdrawal by causing lookup failures.
A forged Negative result can deny service, but cannot authorize an
issuer. A poisoned resolver can repeat a false answer each time the
consumer refreshes, beyond the consumer's own cache limits.

Subject Authorities SHOULD sign `_oauth-issuer-policy.{A}` with
DNSSEC. Consumers MUST validate the answer to that query, including
a negative answer, with DNSSEC ({{RFC4033}}, {{RFC4035}}), either
themselves or through a trusted validating resolver reached over an
authenticated channel, such as DNS over HTTPS or DNS over TLS
({{Section 4.9.3 of RFC4035}}). A Secure or Insecure answer is
processed. A consumer relying on a resolver treats an answer as
Insecure only if that resolver validates every answer, because an
unset AD bit alone does not distinguish an insecure zone from an
unvalidated answer. Any other validation result, including Bogus, no trust
anchor, or validation that is unavailable, is Indeterminate. This
requirement does not cover address lookups for a policy host, which
TLS authenticates.

Consumers MUST discard records whose `authority=` differs from `A`
({{dii-lookup}}), which prevents a wildcard carrying another
domain's authorization from applying to the queried namespace.
Avoid wildcard TXT records and monitor for unexpected changes
across resolvers.

## Policy Hosts {#third-party-policy-hosts}

On a shared host, TLS can authenticate the correct host even when
a routing or cache error serves another customer's document.
Administrators SHOULD avoid shared hosting unless they control
routing, authenticated origin access, cache invalidation, and
tenant isolation.

Both the DNS `authority=` and the document's `subject_authority`
MUST match the queried authority, so that a policy intended for
one namespace cannot be applied to another.

A Subject Authority using shared infrastructure it does not fully
control SHOULD publish a `signed_policy` with a key held outside
that infrastructure and bound through an independent channel.
For example, a `key=` directive lets a consumer verify the policy
even if the hosting provider controls the HTTPS response.

An intermediary can strip both `signed_policy` and the outer
`crit`, and only a signature requirement established independently,
through `key=` or local policy, prevents that downgrade. A consumer
requiring a signature MUST NOT accept TLS alone ({{signed-policy}}).
The host can still withhold the policy or replay an older one
within the limits of {{policy-replay}}.

## Policy Conflicts and Determinism {#policy-conflicts}

Record order cannot decide which issuer to trust: {{dii-lookup}}
combines inline issuers, gives a valid pointer precedence, and
rejects conflicting pointers. Verifiers using different Public
Suffix List snapshots can nevertheless query different authorities
(Section 4.5.2 of {{TRUST-FRAMEWORK}}).

## Mechanism Limits {#mechanism-limits}

The Resource Authorization Server MUST NOT apply a policy outside
its Subject Authority's namespace. Inline publication can express
only an issuer identifier, so publishers MUST use the HTTPS form
for tenant, format, or time restrictions, for formats other than
`email`, and for explicit denial.
An inline record with no issuer is malformed.

## Unauthenticated Email Local-Part {#email-local-part}

DAI checks authority over the registrable domain but cannot
establish that the subject controls a particular mailbox. Case
folding, stripping plus tags, or merging aliases can link the wrong
account if the issuer and Resource Authorization Server disagree
on mailbox equivalence (Section 7.4 of {{TRUST-FRAMEWORK}}).

## Single-Issuer Multi-Tenant Identity Providers {#dii-multi-tenant}

Subject Authorities SHOULD prefer per-tenant issuer identifiers.
Where tenants share an issuer identifier, the Subject Authority
SHOULD authorize only specific (`issuer`, `tenant`) pairs. This
relies on the provider isolating tenants and including `tenant`
as required by Section 6.1 of {{ID-JAG}}. A matching claim alone
cannot establish that isolation, so Subject Authorities SHOULD treat
a shared-issuer listing as a long-lived delegation and review the
provider's tenant isolation before publishing it.

An inline record cannot match an assertion carrying `tenant`,
even with a per-tenant issuer identifier. An issuer that omits the
claim can match a tenantless entry under the DAI comparison alone,
although the grant profile's checks still apply.

If a profile does not attest `tenant`, DAI cannot distinguish the
tenants of a shared issuer, so Subject Authorities SHOULD NOT
authorize such a provider under that profile unless it uses
per-tenant issuer identifiers.

## Denial of Service, Amplification, and SSRF {#dos-ssrf}

An untrusted issuer can cause DNS queries and HTTPS fetches for
many domains. Consumers MUST enforce global and per-Subject-Authority
rate limits and bound concurrent lookups. They can also limit the
number of distinct authorities queried per interval and classify
excess lookups as Indeterminate.

Consumers SHOULD prefer cached results within {{dii-caching}} and
SHOULD defer live lookups until after client authentication and
inexpensive assertion checks, including signature, audience, and
expiry (Section 5.2 of {{TRUST-FRAMEWORK}}).

In both modes an untrusted party can control the address to which
a policy host resolves. Apply the address, timeout, and size limits
in Section 5.3 of {{TRUST-FRAMEWORK}} before relying on document
validation. {{dii-https-url}} prohibits redirects.

# Privacy Considerations {#privacy}

A lookup exposes the Subject Authority and timing to DNS operators,
and the policy host also learns the Resource Authorization Server's
egress address. An employer operating the host could infer where
and when employees sign in, even if the request omits the full
email address.

Resource Authorization Servers SHOULD use a privacy-preserving
resolver path and SHOULD NOT perform lookups until needed for a
specific verification decision. Consumers SHOULD reuse policies
within {{dii-caching}} to reduce timing disclosure.

Published policies can reveal identity providers, tenant identifiers,
and contract end dates. Publish only the information needed for
verification.

# Operational Considerations {#operational}

Publish a separate policy for each registrable domain. Check
coverage for regional issuers, shared tenants, and migrations
before enabling enforcement. Guest users depend on their own
domain's authorization.

Before adding DAI to its Trust Policy, a Resource Authorization
Server can record lookup outcomes and match results without
affecting acceptance. Once listed, the method is
mandatory (Section 3.2.1 of {{TRUST-FRAMEWORK}}), and publishers
cannot waive enforcement.

Subject Authorities SHOULD lower DNS TTLs in advance of a host
change. Allow time for old records and documents to expire
({{withdrawal-latency}}). Verify that the host serves
`application/json` even for a path without a file extension.

To change issuers, publish both entries during the transition.
Changing even a trailing slash in an issuer identifier requires
an updated policy ({{dii-verification}}).

To rotate a pinned policy signing key without interrupting service,
follow these steps.

1. Publish the new thumbprint alongside the old one.
2. Keep signing with the old key until all authoritative servers
   publish both pins. Then wait the full previous TTL plus any
   minimum freshness lifetime consumers apply.
3. Sign with the new key and a later `iat`. Remove the old pin
   after cached copies signed with the old key expire.

To withdraw all authorizations, remove the TXT records (Negative)
or publish an empty `authorized_issuers` array (explicit denial).
Deleting the HTTPS document produces an Indeterminate result and
can leave a cached policy usable under {{cache-replacement}}.

# IANA Considerations

## Well-Known URI for Issuer Authorization Policy

IANA is requested to register this entry in the "Well-Known URIs"
registry {{RFC8615}}.

URI Suffix:
: `oauth-issuer-policy`

Change Controller:
: IETF

Specification Document:
: This document

Status:
: permanent

Related Information:
: None

## Underscored DNS Node Name

IANA is requested to register this entry in the "Underscored and
Globally Scoped DNS Node Names" registry {{RFC8552}} {{RFC8553}}.

RR Type:
: TXT

_NODE NAME:
: `_oauth-issuer-policy`

Reference:
: This document, {{dii-dns-record}}

## Trust Method Registrations

IANA is requested to register this entry in the JWT Grant Trust
Methods registry (Section 10.3 of {{TRUST-FRAMEWORK}}).

Identifier:
: `domain_authorized_issuer`

Category:
: `subject_namespace_authorization`

Parameters:
: `lookup` (OPTIONAL string). The only defined value, `https_only`,
  selects {{trust-method-https-authorized-issuer}}.

Change Controller:
: IETF

Reference:
: This document

## Issuer Authorization Policy Directives Registry {#iana-dii-directives}

IANA is requested to create the "OAuth Issuer Authorization Policy
DNS Directives" registry in the "OAuth Parameters" group under
Specification Required {{RFC8126}}. Each entry contains a Directive
Name using characters from `[a-z0-9_-]`, a Description, a Change
Controller, and a Reference.

The designated expert checks name uniqueness, conformance to the
`value` production in {{dii-dns-record}}, and rules for multiplicity
and duplicates. A directive that narrows authorization MUST NOT be
registered unless its specification defines a new version token,
because older consumers would otherwise ignore the restriction.

For the initial entries the Change Controller is the IETF and the
Reference is {{dii-dns-record}} of this document.

| Directive Name | Description |
|-|-|
| `v` | Version token, always first |
| `authority` | Subject Authority in A-label form |
| `uri` | HTTPS URL of the policy |
| `key` | Signing key thumbprint for a pointer |
| `issuer` | Authorized Grant Issuer identifier |

## Issuer Authorization Policy Members Registry {#iana-dii-members}

IANA is requested to create the "OAuth Issuer Authorization Policy
Members" registry in the "OAuth Parameters" group under
Specification Required {{RFC8126}}. Each entry contains a Member
Name, Description, Decision-Affecting flag, Change Controller,
and Reference.

The designated expert checks name uniqueness, JSON type, semantics,
and the Decision-Affecting flag (Section 2 of {{TRUST-FRAMEWORK}}).
For decision-affecting members, the specification describes how
consumers that do not recognize the member behave.

A member that narrows authorization MUST NOT be registered unless
its specification requires publishers to name it, or a top-level
member defined alongside it, in `crit`. Section 4.3 of
{{TRUST-FRAMEWORK}} limits `crit` to the
enclosing object, so it cannot name members inside issuer entries.

For the initial entries the Change Controller is the IETF and the
Reference is {{dii-document}} of this document. The additional
reference for `crit` is Section 4.3 of {{TRUST-FRAMEWORK}}.

| Member Name | Description | Decision-Affecting |
|-|-|-|
| `subject_authority` | Namespace covered | Yes |
| `authorized_issuers` | Array of issuer entries | Yes |
| `issuer` | Issuer identifier in an entry | Yes |
| `tenant` | Issuer tenant in an entry | Yes |
| `subject_identifier_formats` | Permitted formats in an entry | Yes |
| `valid_from` | Inclusive start in an entry | Yes |
| `valid_until` | Exclusive end in an entry | Yes |
| `last_updated` | Publication time | No |
| `signed_policy` | Signed policy JWT | No |
| `crit` | Members requiring processing | Yes |

## Media Type Registration {#iana-dii-media-type}

IANA is requested to register the following media type in the "Media
Types" registry for the signed Issuer Authorization Policy
({{signed-policy}}).

Type name:
: `application`

Subtype name:
: `issuer-authorization-policy+jwt`

Required parameters:
: N/A

Optional parameters:
: N/A

Encoding considerations:
: 8bit. The value is a JWT in JWS Compact Serialization
  ({{Section 10.3.1 of RFC7519}}).

Security considerations:
: See {{signed-policy}} and {{dii-security}} of this document.

Interoperability considerations:
: N/A

Published specification:
: This document ({{signed-policy}})

Applications that use this media type:
: Subject Authorities that sign Issuer Authorization Policies, and
  Resource Authorization Servers that verify them

Fragment identifier considerations:
: N/A

Additional information:
: Deprecated alias names for this type: N/A; Magic number(s): N/A;
  File extension(s): N/A; Macintosh file type code(s): N/A

Person and email address to contact for further information:
: Karl McGuinness, public@karlmcguinness.com

Intended usage:
: COMMON

Restrictions on usage:
: none

Author:
: Karl McGuinness

Change controller:
: IETF

--- back

# Design Rationale

This appendix is non-normative.

## Following Existing DNS Authority Patterns {#dns-authority-patterns}

Domain owners already publish authorization decisions in DNS.
DAI uses a TXT record for explicit opt-in, as in MTA-STS
{{RFC8461}}, and lets the owner name authorized parties, as in
CAA {{RFC8659}}. DAI uses the framework's registrable domain
(Section 4.5 of {{TRUST-FRAMEWORK}}), whereas DMARC uses a DNS
tree walk {{RFC9989}}.

Other mechanisms answer related questions.

- WebFinger {{RFC7033}}, OpenID Connect Discovery {{OIDC-DISCOVERY}},
  and {{I-D.sanz-openid-dns-discovery}} help clients find issuers,
  while DAI checks the issuer of an assertion already received.
- A federation operator can attest to an issuer's scope using
  {{SHIBMD}}, including across federations through {{EDUGAIN}},
  whereas with DAI the domain owner publishes that scope directly.
- FastFed {{FASTFED}} automates bilateral configuration, while a
  DAI policy is available to any verifier.
- The Email Verification Protocol {{I-D.hardt-email-verification}}
  identifies who can verify control of a mailbox, and a domain can
  use different providers for email and single sign-on.

## Generic Record Name {#rationale-generic-name}

The DNS label, URI suffix, and version token name the Issuer
Authorization Policy, so a policy can also authorize future
identifier formats with DNS-based authorities by listing them. The
framework separately
defines `grant_issuer_trust_policy_uri` for discovering
the Resource Authorization Server's Trust Policy (Section 4.1 of
{{TRUST-FRAMEWORK}}).

## First-Class Tenant Binding {#rationale-tenant-binding}

Section 6.1 of {{ID-JAG}} defines the `tenant` claim. A dedicated
member lets the domain owner authorize a particular customer of a
shared provider without a general language for matching claims.

## Choosing Between DNS-Published and HTTPS-Only Authority {#rationale-https-only}

Inline publication avoids dependence on a TLS certificate, and
HTTPS-only lookup fixes the policy location independently of
the TXT record. A general pointer gives the domain owner more
hosting options but relies on both DNS and the selected host
({{transport-integrity}}, {{https-only-trust-model}}).

## DNS Opt-In and Dedicated Policy Host {#rationale-opt-in}

An automatic fallback to the domain's web origin would let a site
builder or a party controlling a dangling redirect publish a policy
for a domain that never adopted DAI. Requiring the TXT record
makes adoption explicit. A separate host lets an organization
operate its policy independently of its public website.

# Open Questions {#future-extensions}
{: removeInRFC="true"}

Please discuss these questions on the OAuth mailing list
(oauth@ietf.org). Each question links to its GitHub issue.

## Federation-Bound Issuer Authorization Policy
{: toc="exclude"}

How could a verifier bind a domain to a federation Entity and
use a digest in its Entity Configuration ({{OIDF-WKB}}) to
authenticate the dedicated host's policy?
[Issue #89](https://github.com/mcguinness/draft-mcguinness-oauth-id-assertion-framework/issues/89)

## Critical Directives for the DNS Record Form {#crit-dns-form}
{: toc="exclude"}

Could DNS records safely introduce new restrictions without a
new version token ({{iana-dii-directives}}) if publishers could
mark directives as critical?
[Issue #90](https://github.com/mcguinness/draft-mcguinness-oauth-id-assertion-framework/issues/90)

## Evaluation Reports
{: toc="exclude"}

Could aggregate reports like those in {{RFC9990}} help a domain
owner diagnose rejections without revealing where users sign in
({{privacy}})?
[Issue #10](https://github.com/mcguinness/draft-mcguinness-oauth-id-assertion-framework/issues/10)

## Audience-Scoped Delegations
{: toc="exclude"}

A compromised issuer can target any server that trusts it
(Section 7.4 of {{TRUST-FRAMEWORK}}). How could a domain restrict
audiences when it cannot list every recipient and grant profiles
interpret `aud` differently?
[Issue #91](https://github.com/mcguinness/draft-mcguinness-oauth-id-assertion-framework/issues/91)

## Email Verification Protocol Bridge {#email-verification-protocol-bridge}
{: toc="exclude"}

Could a separate method use `_email-verification` records safely?
{{I-D.hardt-email-verification}} uses the email domain and one
issuer origin. DAI uses the registrable domain and distinguishes
issuer paths and tenants.
[Issue #92](https://github.com/mcguinness/draft-mcguinness-oauth-id-assertion-framework/issues/92)

## Grant Issuer Discovery {#assertion-issuer-discovery-client-side}
{: toc="exclude"}

How could a client choose among unordered issuer entries without
disclosing the user's domain before authentication?
[Issue #93](https://github.com/mcguinness/draft-mcguinness-oauth-id-assertion-framework/issues/93)

## Stale Policies
{: toc="exclude"}

Should a Subject Authority be able to shorten the period during
which a consumer can use a stale policy after a lookup failure
({{cache-replacement}})?
[Issue #6](https://github.com/mcguinness/draft-mcguinness-oauth-id-assertion-framework/issues/6)

# End-to-End Example

This example illustrates canonical lookup without a federation.

## Cast

Alice (`alice@example.com`) works for Acme, which controls
`example.com`. A client obtains an ID-JAG from Acme's provider,
`https://idp.example.net`, for the Resource Authorization Server
at `https://api.resource.example`.

## Publication

Acme publishes one TXT record.

~~~
_oauth-issuer-policy.example.com. IN TXT ( "v=oauth-issuer-policy1;"
    "authority=example.com;"
    "issuer=https://idp.example.net" )
~~~

The Resource Authorization Server publishes the following Trust
Policy, in which omitting `lookup` selects canonical lookup.

~~~ json
{
  "resource_authorization_server": "https://api.resource.example",
  "authorization_grant_profiles_supported": [
    "urn:ietf:params:oauth:grant-profile:id-jag"
  ],
  "subject_identifier_formats_supported": ["email"],
  "issuer_trust_methods": [
    {
      "method": "domain_authorized_issuer"
    }
  ]
}
~~~

## Issuance and Token Request

1. The client requests an ID-JAG for Alice from the issuer
   configured for Acme. The JWT contains the following claims.

   ~~~ json
   {
     "iss": "https://idp.example.net",
     "aud": "https://api.resource.example",
     "exp": 1780166400,
     "iat": 1780166100,
     "jti": "5a17...",
     "sub": "user-9241ab",
     "client_id": "8d0c63e1a2b4",
     "email": "alice@example.com",
     "email_verified": true
   }
   ~~~

2. The client presents the ID-JAG at the token endpoint and
   authenticates with `private_key_jwt`.

   ~~~ http
   POST /token HTTP/1.1
   Host: api.resource.example
   Content-Type: application/x-www-form-urlencoded

   grant_type=urn:ietf:params:oauth:grant-type:jwt-bearer
   &assertion=eyJhbGciOiJSUzI1NiIs...
   &client_assertion_type=
   urn:ietf:params:oauth:client-assertion-type:jwt-bearer
   &client_assertion=eyJhbGciOiJFUzI1NiIs...
   ~~~

   Line breaks in the request body are for display only.

## Verification

The Resource Authorization Server authenticates the client and
validates the ID-JAG under Section 5.2 of {{TRUST-FRAMEWORK}}.
From the verified email address it derives `example.com` and
queries `_oauth-issuer-policy.example.com`.

The record's `authority=` matches, and with no pointer the single
inline entry supplies the policy. Its issuer matches `iss` and
neither the entry nor the assertion carries `tenant`, so if local
access checks also pass, the Resource Authorization Server issues
an access token.

## Migration Variant: Pointer Form

To add a backup issuer and limit the original authorization in
time, Acme replaces its inline record with a pointer.

~~~
_oauth-issuer-policy.example.com. IN TXT ( "v=oauth-issuer-policy1;"
    "authority=example.com;"
    "uri=https://oauth-issuer-policy.example.com"
    "/.well-known/oauth-issuer-policy" )
~~~

Acme serves the following document at the default URL, which both
lookup modes now reach.

~~~ json
{
  "subject_authority": "example.com",
  "authorized_issuers": [
    {
      "issuer": "https://idp.example.net",
      "subject_identifier_formats": ["email"],
      "valid_until": "2027-05-30T00:00:00Z"
    },
    {
      "issuer": "https://idp-backup.example.net",
      "subject_identifier_formats": ["email"]
    }
  ],
  "last_updated": "2026-05-29T00:00:00Z"
}
~~~

## Shared Issuer Variant: Multi-Tenant Identity Provider

Suppose Acme instead uses `https://accounts.shared.example`,
which serves many tenants. Acme publishes a pointer to a policy
authorizing only its tenant, `acme-corp`.

~~~ json
{
  "subject_authority": "example.com",
  "authorized_issuers": [
    {
      "issuer": "https://accounts.shared.example",
      "tenant": "acme-corp",
      "subject_identifier_formats": ["email"]
    }
  ],
  "last_updated": "2026-05-29T00:00:00Z"
}
~~~

The assertion matches only if `iss` identifies the shared issuer
and the top-level `tenant` claim equals `acme-corp`. A different or
missing tenant fails ({{dii-multi-tenant}}).

## Signed Policy Variant {#signed-policy-variant}

To keep its hosting provider from changing the policy, Acme signs
it and pins the key with the second record in {{dii-dns-record}}.
The JWS header carries the key, whose thumbprint equals the `key=`
value.

~~~ json
{
  "alg": "ES256",
  "typ": "issuer-authorization-policy+jwt",
  "kid": "acme-2026",
  "jwk": {
    "kty": "EC",
    "crv": "P-256",
    "x": "7QWzqIkkFOOLfZ0lb2BtDcoe3ZW5QeEBNBiGQtpo3Ec",
    "y": "kNIkXmN-FtnaF8nNu-LrSpG6tJzaDabkcgEACiarjkQ"
  }
}
~~~

The payload carries every decision-affecting member the consumer
uses, as `key=` requires ({{policy-integrity}}).

~~~ json
{
  "iss": "example.com",
  "subject_authority": "example.com",
  "authorized_issuers": [
    {
      "issuer": "https://idp.example.net",
      "subject_identifier_formats": ["email"]
    }
  ],
  "iat": 1780160000,
  "exp": 1780203200
}
~~~

The document at the default URL repeats the unsigned members, which
match the signed values, and carries the JWT.

~~~ json
{
  "subject_authority": "example.com",
  "authorized_issuers": [
    {
      "issuer": "https://idp.example.net",
      "subject_identifier_formats": ["email"]
    }
  ],
  "signed_policy": "eyJhbGciOiJFUzI1NiIsInR5cCI6Imlzc3Vl..."
}
~~~

The consumer checks that the `jwk` thumbprint equals the `key=`
value, verifies the signature, checks `iat` and `exp`
({{policy-replay}}), and evaluates the signed members
({{dii-verification}}).

## Failure Variants

Assuming no usable cached policy, DAI fails in each case, and the
Resource Authorization Server returns `invalid_grant`.

- No TXT record yields Negative, even with a document at the
  default URL.
- DNS SERVFAIL yields Indeterminate, and the consumer tries no
  HTTPS location.
- A wildcard answer from `*.example.com` with a different
  `authority=` is discarded. If no recognized record remains
  after filtering, the result is Indeterminate.

# Document History

This non-normative appendix will be removed before publication.
Numbers in parentheses refer to issues and pull requests in the
[shared tracker](https://github.com/mcguinness/draft-mcguinness-oauth-id-assertion-framework/issues).

-01

  * Follow the split and renames in {{TRUST-FRAMEWORK}}. Move signed
    policies, the `issuer-authorization-policy+jwt` registration,
    and shared-host guidance here (#21). Adopt the Grant Issuer term
    and the `grant_issuer_trust_policy_uri` metadata parameter, and
    limit each Trust Policy to one namespace method.
  * Require DNS opt-in for both modes, use the dedicated host for
    HTTPS-only lookup, and prohibit redirects (#23). Remove monitor
    mode (#22). Make the DNS ABNF normative. In HTTPS-only mode, a
    valid record set without the default pointer is Negative (#34,
    #46). Forbid queries in OAuth issuer identifiers and userinfo in
    pointers (#34).
  * Limit a published document to 100 entries and protect consumers
    against unknown restrictions (#27), requiring a narrowing member
    to be named in `crit`. Make member syntax strict. Require
    matching tenants under every grant profile (#26, #34) and a
    `valid_from` earlier than `valid_until`. Accept every registered
    extraction procedure whose Subject Authority is a DNS domain,
    and authorize only `email` unless an entry lists other formats.
  * Recommend `Ed25519` over the deprecated `EdDSA`, and add `key=`
    and rollover (#24). Recommend pinning for critical signatures
    and DNSSEC for the records (#46), and require consumers to
    validate DNSSEC. Reject a policy whose supplied signature a
    consumer processes and cannot verify, or whose `iat` is in the
    future or `exp` does not follow `iat`. Require a processed
    signature to cover every decision-affecting member.
  * Bound caching and withdrawal latency (#25), honoring HTTP
    `no-store`, `no-cache`, and `must-revalidate`, acting as a
    private cache, and keeping the 24-hour limit across 304
    responses. Limit signed policies to 24 hours and retain the
    highest accepted `iat` for the full replay window (#34, #46).
    Require increasing issuance times. Discard cached policies on
    withdrawal of the HTTPS-only opt-in (#54), a changed pointer, or
    `key=` requirements the policy does not meet, and discard an
    inline cache when a pointer appears.
  * Use cached evidence only where it meets the current request, and
    define which failures allow stale use. Evict on an Affirmative or
    Negative result that is not stored, and classify only complete
    DNS answers. Cap signed-policy clock skew at five minutes and
    compare `typ` as RFC 7515 specifies.
  * Describe the Trust Method first. Consolidate lookup,
    verification, and failure handling, summarize lookup outcomes in
    a table, and add DNS record and signed-policy examples. Use
    example namespaces with explicit public suffix rules
    (Section 4.5.1 of {{TRUST-FRAMEWORK}}). Clarify related
    mechanisms (#29), outline federation binding (#20), and present
    future extensions as open questions.

-00

  * Initial version.
