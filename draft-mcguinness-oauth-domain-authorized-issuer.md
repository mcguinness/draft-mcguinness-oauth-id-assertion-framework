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
  ID-JAG:
    title: "Identity Assertion JWT Authorization Grant"
    target: https://datatracker.ietf.org/doc/draft-ietf-oauth-identity-assertion-authz-grant/
    date: false
  TRUST-FRAMEWORK:
    title: "OAuth Identity Assertion Trust Framework"
    target: https://datatracker.ietf.org/doc/draft-mcguinness-oauth-id-assertion-framework/
    date: false

informative:
  OIDF-WKB:
    title: "OpenID Federation Well-Known Binding 1.0"
    target: https://dickhardt.github.io/well-known-binding/main.html
    date: 2026-11-11
    author:
      - name: Dick Hardt
        ins: D. Hardt
  RFC7033:
  RFC9989:
  RFC9990:
  RFC8461:
  RFC8659:
  RFC8785:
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
Method for the OAuth Identity Assertion Trust Framework. A domain
owner lists issuers in DNS or publishes a DNS pointer to an
Issuer Authorization Policy served over HTTPS. A Resource
Authorization Server uses the policy to check whether an issuer
is authorized to assert identities in that domain.

--- middle

# Introduction

An identity provider can sign an assertion for `alice@example.com`
even if the owner of `example.com` has never authorized it.
Membership in a federation alone does not establish authority
over the domain.

The Domain-Authorized Issuer (DAI) Trust Method lets the owner
publish that decision once. For `alice@example.com`, the Resource
Authorization Server queries the TXT records at
`_oauth-issuer-policy.example.com`. The records list issuers or
point to an HTTPS document that can restrict authorization by
tenant, identifier format, or time interval.

Both lookup modes require a DNS record. A Resource Authorization
Server that accepts policies only from a dedicated HTTPS host
uses the record to confirm the owner's opt-in
({{trust-method-https-authorized-issuer}}).

## Relationships {#relationships}

DAI implements the `subject_namespace_authorization` category of
{{TRUST-FRAMEWORK}}. For an Identity Assertion JWT Authorization
Grant (ID-JAG) {{ID-JAG}}, the framework determines the Subject
Authority and governs token processing. DAI defines how to publish
({{publication-profiles}}), retrieve ({{dii-lookup}}), and apply
({{dii-verification}}) that authority's policy.

The Subject Authority lists each issuer directly (Section 7.4 of
{{TRUST-FRAMEWORK}}). DAI works with or without a federation.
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
identifier. In a DNS name or URL, substitute the domain in
A-label form for `{A}`.

# Issuer Authorization Policy Document {#dii-document}

An Issuer Authorization Policy lists the Assertion Issuers that
a Subject Authority authorizes for its namespace. The HTTPS
representation is a JSON object. {{dii-lookup}} maps inline DNS
records to the same model.

`subject_authority`
: REQUIRED. String identifying the Subject Authority. Publishers
  MUST use A-label form for DNS domains {{RFC5891}}.

`authorized_issuers`
: REQUIRED. Array of issuer objects. An empty array explicitly
  denies all issuers. Retrieval of a valid policy is Affirmative
  even when no issuer can match ({{dii-failures}}).

`last_updated`
: OPTIONAL. Publication time in {{RFC3339}} date-time format.
  This member does not affect authorization.

`signed_policy`
: OPTIONAL. String containing a signed JWT ({{signed-policy}}).

`crit`
: OPTIONAL. Nonempty array of member names processed under
  Section 4.3 of {{TRUST-FRAMEWORK}}. Publishers using `crit`
  MUST include it in the outer document and, when `signed_policy`
  is present, include the same array in the JWT. The outer copy
  reaches consumers that do not process signatures.

Consumers MUST reject the whole policy as malformed if a required
member is missing, a recognized member has the wrong type or
violates a constraint, or a member name occurs twice in the policy
object or an issuer object. Consumers MUST ignore unknown members
unless named in `crit`. {{signed-policy}} specifies when to process
the JWT.

Each object in `authorized_issuers` describes one authorization.
{{dii-verification}} applies all constraints within a single entry.

`issuer`
: REQUIRED. String containing a valid issuer identifier for the
  grant profile. OAuth issuer identifiers follow
  {{Section 2 of RFC8414}}. They are absolute HTTPS URLs with no
  query or fragment. A path is allowed.

`tenant`
: OPTIONAL. Nonempty string identifying the issuer's tenant
  (Section 6.1 of {{ID-JAG}}). Omission matches only an assertion
  without a `tenant` claim. Use one entry per issuer and tenant pair.

`subject_identifier_formats`
: OPTIONAL. Nonempty array of strings naming Subject Identifier
  formats. Omission permits any format that resolves to this
  Subject Authority, including formats registered later.

`valid_from`
: OPTIONAL. Inclusive start time in {{RFC3339}} date-time format.

`valid_until`
: OPTIONAL. Exclusive end time in {{RFC3339}} date-time format.
  If both bounds are present, `valid_from` cannot be later than
  `valid_until`.

In this example the first issuer's authorization expires at the
start of 2027. The second issuer can act only for one tenant.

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

A `signed_policy` protects the members it carries as claims.
The outer document still contains `subject_authority` and
`authorized_issuers`. A signature covers the full decision only
when the JWT includes every decision-affecting member the consumer
uses (Section 2 of {{TRUST-FRAMEWORK}}).

### When to Verify {#when-to-verify}

A consumer MUST establish the verification key independently of
the channel that delivered the policy, using either a `key=` pin
({{dii-dns-record}}) or a key configured out of band for the
Subject Authority.

- With `key=` or a local requirement for object-level integrity,
  the consumer verifies the JWT and checks that it covers the
  full decision ({{policy-integrity}}).
- Listing `signed_policy` in `crit` requires signature processing.
  A publisher doing so SHOULD also publish `key=`.
- Otherwise, a consumer processes a supplied JWT if it has an
  acceptable key. Without one, it ignores the JWT and evaluates
  the unsigned members, with no protection against tampering or
  replay by the policy host.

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
({{Section 3.11 of RFC8725}}). Implementations MUST support ES256
and SHOULD support EdDSA and ES384. They MAY support RS256 with
keys of at least 2048 bits. The header SHOULD include `kid`.
The payload SHOULD NOT contain a nested `signed_policy`.

The JWT MUST contain `subject_authority`, `iss`, `iat`, and `exp`.
The `iss` claim identifies the party attesting to the policy.
Consumers MUST verify the signature and bind that party to the
Subject Authority as follows.

- With `key=`, verification under a pinned key establishes the
  binding. No further constraint on `iss` applies.
- Otherwise, require `iss` to equal `subject_authority` or identify
  a signer that local policy or an applicable Trust Method establishes
  as controlled by the Subject Authority.

Consumers MUST NOT infer signing authority from the signer's
presence in `authorized_issuers` alone.

### Replay Protection {#policy-replay}

For each Subject Authority, signers MUST give each new
`signed_policy` an `iat` later than that of every previous policy,
including across signing key changes.

Consumers processing a signed policy MUST reject it if it has
expired or if `exp` exceeds `iat` by more than 24 hours. This
applies even to cached policies during stale use.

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
(see {{RFC8785}}). Consumers can use additional unsigned members
under the normal rules for unknown members, subject to the
following restriction.

When `key=` or local policy requires object-level integrity,
consumers MUST verify the JWT before acting on the policy and
MUST NOT use unsigned decision-affecting members. A missing
recognized decision-affecting member needed for evaluation makes
the policy malformed. This includes an outer `crit` with no signed
counterpart. Consumers apply the signed `crit` even if the outer
copy was removed.

# Publication

## Publication Channels {#publication-profiles}

The Subject Authority publishes one or more TXT records at
`_oauth-issuer-policy.{A}`. A pointer to the default URL also
enables HTTPS-only lookup.

| Publication | DNS directive | Policy |
|-|-|-|
| Inline | `issuer=` | DNS lists issuers for assertions without a tenant claim. |
| Pointer | `uri=` | An HTTPS document can restrict each issuer by tenant, format, and time. |
| Dedicated host | `uri=` equal to the default URL | Both lookup modes retrieve the same HTTPS document. |

To publish an issuer identifier containing a semicolon, use the
HTTPS form because a semicolon terminates a DNS directive.

## Dedicated Policy Host {#dedicated-policy-host}

To opt in to HTTPS-only lookup, publish a record whose `uri=`
matches the default URL in {{dii-https-url}} octet for octet.
Construct that URL from the lowercase A-label form of `{A}`.
Neither provisioning the host alone nor publishing a different
pointer or an inline record opts in.

A Subject Authority that lets others claim subdomains SHOULD
reserve `oauth-issuer-policy` ({{Section 10.3 of RFC8461}}).
It can delegate this host to a provider without giving the provider
control of its web origin. Pinning a key limits the provider's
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

Recognition precedes validation. For example,
`v=oauth-issuer-policy1 issuer=x` is recognized but malformed.
After the authority check in {{dii-lookup}}, each remaining record
MUST match the following ABNF ({{RFC5234}}, {{RFC7405}}).
It excludes non-ASCII octets, empty directives, and whitespace
inside names or values.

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
  signing key, base64url-encoded without padding. It can appear
  only in a record containing `uri=`. Two distinct thumbprints
  allow key rollover ({{operational}}).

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

## HTTPS Document URL {#dii-https-url}

The default URL uses the dedicated host and a well-known URI
{{RFC8615}}.

~~~
https://oauth-issuer-policy.{A}/.well-known/oauth-issuer-policy
~~~

This document defines a DNS representation for the `email` format.
The dedicated host requires a Subject Authority with such a
representation.

For both the default URL and a pointer, consumers MUST use HTTPS
GET with TLS server authentication and MUST NOT follow redirects.
All fetches follow Section 5.3 of {{TRUST-FRAMEWORK}}.

Publishers MUST serve the policy as `application/json`. Consumers
MUST require status 200 and that media type or a type with the
`+json` suffix, ignoring media type parameters. The sole exception
is a 304 meeting {{https-policy-document-contract}}.

## HTTPS Policy Document Contract {#https-policy-document-contract}

Consumers MUST validate the complete JSON object under
{{dii-document}}. A single malformed entry invalidates the policy.

Publishers MUST limit documents to 64 KiB and 100 issuer entries.
Consumers MUST support at least those limits and MAY reject larger
policies. They SHOULD bound JSON nesting depth.

For a cached policy, consumers SHOULD use conditional requests
({{Section 4.3.4 of RFC9111}}). Store the `uri=` and `key=` values
used to retrieve and verify it. A consumer MUST NOT renew a policy
on a 304 unless the current record has the same values, the policy
is within the absolute age limit ({{dii-caching}}), and any
`signed_policy` has not expired. Otherwise fetch unconditionally.

A valid 304 renews freshness while preserving the lookup state
and the original age of the cache entry.

# Lookup Procedure {#dii-lookup}

The Resource Authorization Server performs steps 1 and 2 once
in either lookup mode. Canonical lookup continues with steps 3
and 4. HTTPS-only lookup uses {{trust-method-https-authorized-issuer}}
in their place.

1. Query TXT records at `_oauth-issuer-policy.{A}` and classify
   the response under {{dii-dns-record}}.

   - `negative-authoritative` for NXDOMAIN or NOERROR with no
     recognized records, including an empty answer.
   - `affirmative` for NOERROR with at least one recognized record.
   - `indeterminate` for any other outcome, including SERVFAIL,
     REFUSED, timeout, unresolved truncation, or an unavailable
     or untrusted resolution path.

   Proceed only on an `affirmative` response. For any other
   result, consumers MUST NOT fetch over HTTPS. Stop and apply
   {{dii-failures}}.

2. Split each recognized record at `;` and check `authority=`
   before validating other directives. A missing or repeated
   `authority=` makes the response `malformed`. Discard records
   whose authority differs from `A` (Section 4.5 of
   {{TRUST-FRAMEWORK}}) without further validation. If none
   remain, the response is `malformed`.

   Validate all remaining records under {{dii-dns-record}},
   including the limits on distinct pointers and keys. Any
   violation makes the response `malformed`. Stop and apply
   {{dii-failures}} on any `malformed` response.

3. If any validated record contains `uri=`, fetch the policy
   ({{dii-https-url}}) and apply any `key=` requirements. Step 2
   checks the syntax of all `issuer=` values, but none can
   authorize an issuer in this case, even if retrieval fails.
   This ends the lookup.

4. Otherwise, construct a virtual policy with `subject_authority`
   equal to `A` and one entry in `authorized_issuers` for each
   distinct `issuer=` value. Each entry contains only `issuer`.
   Apply the same verification rules as for HTTPS.

## Failure Handling {#dii-failures}

An `affirmative` DNS response means only that a recognized record
exists. The policy lookup has its own result under Section 3.4
of {{TRUST-FRAMEWORK}}.

Affirmative:
: A valid inline or HTTPS policy matches `A`, including a policy
  with no authorized issuers. A valid 304 retains the cached
  policy's state ({{https-policy-document-contract}}).

Negative:
: DNS returned `negative-authoritative`.

Indeterminate:
: Consumers MUST classify every other outcome as Indeterminate.
  This includes failed or malformed DNS responses, failure to
  reach or authenticate the policy host, an unacceptable HTTP
  response, an oversized or malformed document, an authority
  mismatch, or failed signature checks. Once DNS names a host,
  even NXDOMAIN for that host or HTTP 404 or 410 is Indeterminate.

Consumers MUST NOT fall back to another channel or evidence source
(Section 3.3 of {{TRUST-FRAMEWORK}}). Neither Negative nor
Indeterminate satisfies the method (Section 3.4.2 of
{{TRUST-FRAMEWORK}}). {{dii-caching}} limits any use of previously
cached Affirmative evidence.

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
      equality without normalization. For example, `https://a`
      and `https://a/` differ.

   b. Require `tenant` to be absent from both the entry and the
      assertion, or present in both with identical case-sensitive
      values. The latter case requires a grant profile that attests
      the top-level `tenant` claim. Consumers MUST NOT compare
      tenants across issuers.

   c. If `subject_identifier_formats` is present, require it to
      list the assertion's Subject Identifier format.

   d. Apply each time bound that is present. Reject an entry before
      `valid_from`, except that consumers MAY allow up to five
      minutes of clock skew at that bound. They MUST NOT accept
      an entry at or after `valid_until`, even with clock skew.

A valid policy with a matching entry satisfies the method.
Otherwise the Resource Authorization Server rejects the assertion
with the error specified in Section 5.2 of {{TRUST-FRAMEWORK}}.

For example, two entries for one issuer can authorize different
tenants. An assertion for one tenant cannot use the format or
time window of the other tenant's entry.

## Observing Before Enforcing {#observe-before-enforce}

Before adding DAI to its Trust Policy, a Resource Authorization
Server can record lookup outcomes and match results without
affecting acceptance ({{privacy}}). Once listed, the method is
mandatory (Section 3.2.1 of {{TRUST-FRAMEWORK}}).
Publishers cannot waive enforcement.

# Caching {#dii-caching}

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

Consumers MUST NOT treat a DNS result as fresh for more than one
hour unless they validated it with DNSSEC or a validating resolver
reported successful validation over an authenticated channel.
Subject Authorities SHOULD publish DNS records and HTTPS policies
with lifetimes of at most one hour, shorter during revocation.

Consumers MUST cap the age of any cached policy at 24 hours or
less, regardless of TTL, HTTP freshness, or revalidation. Beyond
that limit consumers MUST discard the entry and fetch
unconditionally. The expiry and replay rules in {{policy-replay}}
apply throughout.

## Replacing and Reusing a Policy {#cache-replacement}

An Affirmative or Negative live result replaces the cached entry.
This includes an explicit denial. Under HTTPS-only lookup, a
valid `affirmative` DNS response with no remaining pointer to
the default URL withdraws the opt-in. The consumer MUST discard any
policy cached for that Subject Authority even though the lookup
is Indeterminate ({{trust-method-https-authorized-issuer}}).
A malformed response does not establish withdrawal.

During a transient Indeterminate result, a consumer MAY use a
cached Affirmative policy for up to one hour after freshness ends,
within the absolute age limit. Repeated failures cannot extend
this interval (Section 3.4.2 of {{TRUST-FRAMEWORK}}).

## Other Lookup Results {#cache-results}

Consumers SHOULD cache Negative results to limit lookup work, but
MUST NOT exceed the shorter of one hour and the DNS answer's
lifetime. Use the negative TTL from {{RFC2308}} for NXDOMAIN or
NODATA and the remaining TXT record set TTL for an answer with no
recognized records. Five minutes or the remaining lifetime, if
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

# Trust Methods {#trust-methods}

## domain_authorized_issuer {#trust-method-domain-authorized-issuer}

The `domain_authorized_issuer` method authorizes the Assertion Issuer
when the Subject Authority's policy contains a matching entry
({{dii-verification}}). Omitting `lookup` selects canonical lookup
({{dii-lookup}}).

~~~ json
{
  "method": "domain_authorized_issuer"
}
~~~

## HTTPS-Only Deployment Variant {#trust-method-https-authorized-issuer}

The OPTIONAL `lookup` member, when present, MUST be the string
`https_only`. This selects the dedicated host for the same method.

~~~ json
{
  "method": "domain_authorized_issuer",
  "lookup": "https_only"
}
~~~

After steps 1 and 2 of {{dii-lookup}}, the Resource Authorization
Server MUST apply these rules to the validated records.

1. Check for the exact opt-in in {{dedicated-policy-host}}. If
   no remaining record contains the default `uri=`, stop with an
   Indeterminate result and discard the cached policy as specified
   in {{cache-replacement}}.
2. Fetch the policy at the independently constructed default URL
   ({{dii-https-url}}) and enforce any `key=` directives. Failure
   to resolve the dedicated host is Indeterminate.

The Resource Authorization Server MUST NOT use the TXT records
to supply issuers or select a host or path in this mode. The same
policy validation and issuer checks apply ({{dii-verification}}).

## Choosing the Lookup Mode {#combining-dai-methods}

Canonical lookup accepts both inline issuers and DNS-selected
policy locations. Choose HTTPS-only lookup to restrict retrieval
to the dedicated host ({{https-only-trust-model}}).

A Trust Policy lists at most one namespace method (Section 3.1 of
{{TRUST-FRAMEWORK}}). The Resource Authorization Server MUST NOT
try the other lookup mode if the selected mode fails or evaluate
both as alternatives for the same assertion.

# Security Considerations {#dii-security}

## Namespace Authority Bootstrap

DAI relies on control of the registrable domain (Section 4.5.3
of {{TRUST-FRAMEWORK}}). A domain takeover or compromised registrar
account can therefore change who may assert identities. Verifying
a legal entity's identity requires separate evidence.

An operator that controls DNS can also change mail routing and
receive account recovery messages. Even where account recovery
requires stronger evidence, DAI makes DNS control relevant to
sign-in. The impact depends on the other checks the Resource
Authorization Server requires.

## Transport Integrity {#transport-integrity}

Inline publication relies on DNS. For a pointer, DNS selects the
policy host and TLS authenticates that host ({{dii-https-url}}).
Publishers can use CAA {{RFC8659}} and Certificate Transparency
monitoring to reduce the risk of certificate misissuance.

## HTTPS-Only Authority Trust Model {#https-only-trust-model}

With HTTPS-only lookup, changing a TXT record alone can create or
withdraw the opt-in or disrupt key verification. It cannot select
a different host or supply authorized issuers.

Control of the dedicated host still matters. An unclaimed subdomain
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
DNSSEC. Consumers performing DNSSEC validation MUST classify a
validation failure as `indeterminate`. Other consumers SHOULD use
an authenticated channel to a trusted resolver, such as DNS over
HTTPS or DNS over TLS.

Consumers MUST discard records whose `authority=` differs from `A`
({{dii-lookup}}). This prevents a wildcard carrying another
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
MUST match the queried authority. Otherwise a policy intended for
one namespace could be applied to another.

A Subject Authority using shared infrastructure it does not fully
control SHOULD publish a `signed_policy` with a key held outside
that infrastructure and bound through an independent channel.
For example, a `key=` directive lets a consumer verify the policy
even if the hosting provider controls the HTTPS response.

An intermediary can strip both `signed_policy` and the outer
`crit`. Only a signature requirement established independently,
through `key=` or local policy, prevents that downgrade. A consumer
requiring a signature MUST NOT accept TLS alone ({{signed-policy}}).
The host can still withhold the policy or replay an older one
within the limits of {{policy-replay}}.

## Policy Conflicts and Determinism {#policy-conflicts}

Record order cannot decide which issuer to trust. {{dii-lookup}}
combines inline issuers, gives a valid pointer precedence, and
rejects conflicting pointers. Verifiers using different Public
Suffix List snapshots can nevertheless query different authorities
(Section 4.5.2 of {{TRUST-FRAMEWORK}}).

## Mechanism Limits {#mechanism-limits}

The Resource Authorization Server MUST NOT apply a policy outside
its Subject Authority's namespace. Inline publication can express
only an issuer identifier. Publishers MUST use the HTTPS form
for tenant, format, or time restrictions and for explicit denial.
An inline record with no issuer is malformed.

## Unauthenticated Email Local-Part {#email-local-part}

DAI checks authority over the registrable domain. It cannot
establish that the subject controls a particular mailbox. Case
folding, stripping plus tags, or merging aliases can link the wrong
account if the issuer and Resource Authorization Server disagree
on mailbox equivalence. See Section 7.4 of {{TRUST-FRAMEWORK}}.

## Single-Issuer Multi-Tenant Identity Providers {#dii-multi-tenant}

Subject Authorities SHOULD prefer per-tenant issuer identifiers.
Where tenants share an issuer identifier, the Subject Authority
SHOULD authorize only specific (`issuer`, `tenant`) pairs. This
relies on the provider isolating tenants and including `tenant`
as required by Section 6.1 of {{ID-JAG}}. A matching claim alone
cannot establish that isolation.

An inline record cannot match an assertion carrying `tenant`,
even with a per-tenant issuer identifier. An issuer that omits the
claim can match a tenantless entry under the DAI comparison alone.
The grant profile's checks still apply.

If a profile does not attest `tenant`, DAI cannot distinguish the
tenants of a shared issuer. Subject Authorities SHOULD NOT authorize
such a provider under that profile unless it uses per-tenant issuer
identifiers.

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

A lookup exposes the Subject Authority and timing to DNS operators.
The policy host also learns the Resource Authorization Server's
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
before enabling enforcement ({{observe-before-enforce}}).
Guest users depend on their own domain's authorization.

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

Registers the following well-known URI in the IANA "Well-Known URIs"
registry {{RFC8615}}, for use by this document:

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

The suffix names the document rather than the consuming framework;
see {{rationale-generic-name}}.

## Underscored DNS Node Name

Registers the following entry in the IANA "Underscored and Globally
Scoped DNS Node Names" registry per {{RFC8552}} and {{RFC8553}}, for
use by this document:

RR Type:
: TXT

_NODE NAME:
: `_oauth-issuer-policy`

Reference:
: This document, {{dii-dns-record}}

## Trust Method Registrations

This document registers the following entry in the Identity
Assertion Trust Methods registry
(Section 10.3 of {{TRUST-FRAMEWORK}}):

Identifier:
: `domain_authorized_issuer`

Category:
: `subject_namespace_authorization`

Parameters:
: `lookup` (string, OPTIONAL; the value `https_only` selects the
  HTTPS-only lookup mode, {{trust-method-https-authorized-issuer}})

Change Controller:
: IETF

Reference:
: This document

## Issuer Authorization Policy Directives Registry {#iana-dii-directives}

IANA is requested to establish a new registry titled "OAuth Issuer
Authorization Policy DNS Directives" under the "OAuth Parameters"
registry group, for the `name=value` directives carried in the DNS
TXT record ({{dii-dns-record}}).

Registration policy: Specification Required {{RFC8126}}.

Each entry contains a Directive Name (character set `[a-z0-9_-]`), a
Description, a Change Controller, and a Reference.

Designated Expert instructions: the expert verifies that:

- the directive name is unique;
- its value syntax is specified within the ABNF value production of
  {{dii-dns-record}} (ASCII, no `;`, no whitespace); and
- its multiplicity and duplicate-handling rules are stated.

A directive that narrows what a record authorizes, so that a consumer
ignoring it would accept more than the Subject Authority intended,
MUST NOT be registered unless its specification also defines a new
version token ({{dii-dns-record}}). Consumers that do not implement
the directive then ignore the record rather than the directive.

Initial entries:

| Directive Name | Description | Change Controller | Reference |
|-|-|-|-|
| `v` | Version token; appears first | IETF | This document |
| `authority` | Subject Authority this record binds (A-label) | IETF | This document |
| `uri` | HTTPS URL of an Issuer Authorization Policy document | IETF | This document |
| `key` | Thumbprint of the `signed_policy` signing key (pointer records only) | IETF | This document |
| `issuer` | An authorized Assertion Issuer identifier | IETF | This document |

## Issuer Authorization Policy Members Registry {#iana-dii-members}

IANA is requested to establish a new registry titled "OAuth Issuer
Authorization Policy Members" under the "OAuth Parameters" registry
group, for the JSON members of the Issuer Authorization Policy
document ({{dii-document}}).

Registration policy: Specification Required {{RFC8126}}.

Each entry contains a Member Name, a Description, whether the member
is decision-affecting, a Change Controller, and a Reference.

Designated Expert instructions: the expert verifies that:

- the member name does not collide with an existing member;
- its JSON type and semantics are specified;
- the registration states whether the member is decision-affecting
  (Section 2 of {{TRUST-FRAMEWORK}}); and
- any decision-affecting member states how a consumer that does not
  recognize it behaves.

The default is to ignore unrecognized members. A member requiring
fail-closed handling uses the `crit` mechanism of Section 4.3 of
{{TRUST-FRAMEWORK}}.

A member that narrows what a policy authorizes, so that a consumer
ignoring it would accept more than the Subject Authority intended,
MUST NOT be registered unless publishers can list it, or a top-level
member its specification defines alongside it, in `crit`. The `crit`
member does not reach members of `authorized_issuers` entries.

Initial entries; all are decision-affecting except `last_updated` and
`signed_policy`:

| Member Name | Description | Change Controller | Reference |
|-|-|-|-|
| `subject_authority` | Subject Authority this policy applies to | IETF | This document |
| `authorized_issuers` | Array of authorized issuer objects | IETF | This document |
| `issuer` | Authorized Assertion Issuer identifier (within an entry) | IETF | This document |
| `tenant` | Issuer-side tenant identifier (within an entry) | IETF | This document |
| `subject_identifier_formats` | Permitted Subject Identifier formats (within an entry) | IETF | This document |
| `valid_from` | Delegation start time (within an entry) | IETF | This document |
| `valid_until` | Delegation end time (within an entry) | IETF | This document |
| `last_updated` | Policy publication time | IETF | This document |
| `signed_policy` | Signed JWT of the policy members | IETF | This document |
| `crit` | Names decision-affecting members that a consumer has to understand to process the document | IETF | This document; Section 4.3 of {{TRUST-FRAMEWORK}} |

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
: 8bit; the value is a JWT in JWS Compact Serialization, a sequence of
  base64url-encoded values separated by periods ({{Section 10.3.1 of RFC7519}}).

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

DAI applies the authority-publication pattern that domain owners already
use for CAA {{RFC8659}}, MTA-STS {{RFC8461}}, SPF, DKIM, DMARC, and the
Email Verification Protocol {{I-D.hardt-email-verification}}. Section 3
of {{TRUST-FRAMEWORK}} describes how a Resource Authorization Server
evaluates such evidence. The `name=value` record syntax is closest to
DMARC's, and DMARC's experience with the organizational-domain boundary
informs Section 4.5 of {{TRUST-FRAMEWORK}}. DMARC has since replaced the
Public Suffix List with a DNS tree walk ({{RFC9989}}); see the Public
Suffix List discussion there.

Unlike CAA (deployment-time), SPF/DKIM (spam-score signal), and
MTA-STS (inbound mail), the `_oauth-issuer-policy` record is
consumed during user sign-in ({{operational}}).

Relationship to issuer discovery. WebFinger {{RFC7033}} and OpenID
Connect Discovery tell a client, given a user identifier, where to
authenticate the user. DAI tells a verifier, given an assertion,
whether its issuer is authorized for the subject's namespace. DAI is
published per namespace (not per user), over a DNS channel whose
control establishes the authority binding, and carries authorization
semantics (validity windows, tenant binding, format restrictions)
that a discovery record does not.

An earlier proposal, {{I-D.sanz-openid-dns-discovery}}, published a
domain's OpenID issuer in a similar DNS TXT record, also for
discovery. Client-side discovery layered on DAI is out of scope
({{assertion-issuer-discovery-client-side}}).

Relationship to federation-scoped and bilateral mechanisms. SAML
federations such as InCommon constrain an identity provider's
namespaces with the scope metadata extension {{SHIBMD}}, which
interfederation services such as eduGAIN {{EDUGAIN}} carry between
federations. There, the federation operator attests scope. DAI's
authorization is instead published by the namespace owner, where any
verifier can retrieve it.

Software-as-a-service providers commonly have a customer prove
control of its domain with a one-time DNS challenge and then
configure its identity provider. FastFed {{FASTFED}} automates such a
relationship, with administrator approval on both sides. Both are
bilateral configuration held by the parties to one relationship, not
an authorization any verifier can retrieve.

Relationship to the Email Verification Protocol. EVP
{{I-D.hardt-email-verification}} also publishes an email domain's
issuer in DNS: its relying party resolves
`_email-verification.{domain}` at verification time and rejects a
token whose `iss` does not match. The two records differ in role and
in scope.

In role, EVP names the issuer that verifies *control of an email
address*, while DAI names the issuers *authorized to assert
identities* in a namespace. A domain that uses one provider for mail
and another for single sign-on can rightly give different answers.

In scope, EVP allows exactly one issuer, an HTTPS origin with no
path, for the raw email domain and for EVP tokens only. DAI, in
contrast:

- allows several issuers with full issuer identifiers (including
  path components);
- binds them to tenants;
- carries authorization constraints; and
- normalizes to the registrable domain.

Convergence on a shared record or node name is possible future work
({{email-verification-protocol-bridge}}).

## Generic Record Name {#rationale-generic-name}

The DNS node name, well-known URI suffix, and version token name the
document they locate (the Issuer Authorization Policy), not the
identity framework consuming it. No member or directive is specific
to email or identity assertions; `subject_identifier_formats`
({{RFC9493}}) expresses the subject class. The identity-specific
machinery lives in {{TRUST-FRAMEWORK}}, whose discovery parameter,
`identity_assertion_trust_policy_uri` (Section 4.1 of
{{TRUST-FRAMEWORK}}), is identity-scoped for that reason.

A future Subject Identifier format with a DNS-publishable Subject
Authority reuses `domain_authorized_issuer` and this record
(Section 4.5 of {{TRUST-FRAMEWORK}}), where an
identity-scoped name would force a second record at a second DNS
name. One
per-domain policy surface, extended through registered members,
follows the `oauth-authorization-server` metadata precedent.

## First-Class Tenant Binding {#rationale-tenant-binding}

Shared-issuer multi-tenant identity providers (Google Workspace,
Auth0 in some configurations, Microsoft Entra B2B in some flows) are
common and serve many customer tenants under one issuer URL.
Authorizing one without tenant binding would authorize every tenant
of that identity provider for the namespace, which is almost never
the intent. An entry without `tenant` therefore matches only
assertions that carry no `tenant` claim.

The `tenant` member of an `authorized_issuers[]` entry binds
authorization to the tenant identifier in the top-level `tenant`
claim (Sections 3.1 and 6.1 of {{ID-JAG}}). The Subject Authority's choice of
tenant becomes observable on the wire and verifiable per assertion.
The identity provider's tenant isolation is still trusted
({{dii-multi-tenant}}).

A generic claim-matching mechanism was considered instead.
First-class `tenant` was preferred because {{ID-JAG}} standardizes
the claim name, the deployment intent is unambiguous, and the wire
format is simpler.

## Choosing Between DNS-Published and HTTPS-Only Authority {#rationale-https-only}

Canonical DNS-first lookup and HTTPS-only lookup are not strictly
ordered by security strength; they trade different risks
({{transport-integrity}}, {{https-only-trust-model}}). The inline
DNS form resists TLS misissuance; an attacker needs DNS-write or
DNSSEC-bypass capability. HTTPS-only lookup resists substitution of
the TXT record's issuers or policy location, but a DNS redirect
combined with TLS misissuance defeats it. The DNS pointer form is
exposed to both.

A Subject Authority with strong DNSSEC and weak TLS-issuance
controls favors the inline DNS form. A Subject Authority with
strong CAA/CT monitoring that prefers to keep its issuer list out of
DNS favors the dedicated host and HTTPS-only lookup.

## DNS Opt-In and Dedicated Policy Host {#rationale-opt-in}

Fetching a well-known URL on the Subject Authority's apex whenever
DNS reports no record would make every domain DAI-covered unless it
opted out. An attacker who could serve content on a domain's apex
could then publish a policy for a domain that never adopted DAI,
with no DNS forgery, through:

- a dangling address record;
- a site builder that lets customers place files at arbitrary
  paths; or
- a takeover of a host the apex redirects to.

This document follows MTA-STS {{RFC8461}} instead. The TXT record is
the opt-in in both lookup modes; for the HTTPS-only lookup mode its
`uri=` names the dedicated host's default URL, the policy lives on
that host, and redirects are not followed. A host name alone is not
an opt-in ({{dedicated-policy-host}}). The cost is that a Subject
Authority with no control of its DNS cannot participate. The full
JSON policy remains available to every Subject Authority through the
`uri=` pointer.

# Future Extensions {#future-extensions}

This appendix is non-normative. It sketches deferred features that
future specifications may register.

## Federation-Bound Issuer Authorization Policy

Where a Subject Authority is a federation Entity, a future extension
could authenticate the Issuer Authorization Policy on the dedicated
policy host through a digest in the Entity Configuration of the
Entity that serves it, using a mechanism such as the proposed
Well-Known Binding specification {{OIDF-WKB}}. The Subject Authority
would still author and publish the policy under `{A}`; federation
would add integrity protection, not move namespace authority to a
trust anchor. That protection depends on federation enrollment and
key control being independent of the domain publication channel.
Such an extension would need to define:

- Coverage of the HTTPS-only lookup mode. Inline DNS TXT policies
  would not be covered, and a `uri=` pointer only if it names the
  default URL.
- An exact mapping from Subject Authority `{A}` to Entity Identifier
  `https://oauth-issuer-policy.{A}`, with no path or explicit port,
  as {{OIDF-WKB}} requires of any protocol whose peer identifier is
  not an `https` URL. A binding keyed to an Entity's own well-known
  URIs ({{OIDF-WKB}}) covers documents only on the Entity
  Identifier's host, and the fixed label keeps any other subdomain
  Entity from speaking for the registrable domain.
- A trust-anchor parameter on `domain_authorized_issuer`, separate
  from any `openid_federation.trust_anchors` configuration.
- Indeterminate outcomes for a missing binding, digest mismatch, or
  trust-chain failure, with no fallback to an unbound policy.
- A cache lifetime bounded by the minimum of this document's caching
  limits, the Entity Configuration's `exp`, and the trust chain's
  expiry.
- Revocation handling: overlapping old and new digests lets an origin
  attacker replay a policy that still authorizes a revoked issuer.
  Emergency revocations should omit that overlap, as {{OIDF-WKB}}
  specifies for any replacement that is a revocation, while
  accounting for residual exposure from cached Entity Configurations.

## Critical Directives for the DNS Record Form {#crit-dns-form}

In the JSON document, an extension can mark a new decision-affecting
top-level member critical with `crit` ({{dii-document}}), and
already-deployed consumers honor it. An extension that narrows
`authorized_issuers` entries defines a top-level member for
publishers to list in `crit`, since `crit` does not reach entry
members ({{iana-dii-members}}).

The DNS record form has no per-directive criticality mechanism. Its
version token ({{dii-dns-record}}) prevents misinterpretation of
incompatible future syntax by making unrecognized versions ignored.
As a result, a Subject Authority that publishes only an unrecognized
version is Negative to an older consumer. A future extension that
needs per-directive fail-closed semantics in the DNS form would
define a `crit=` directive and its recognition rules.

## Evaluation Reports

A Subject Authority learns which assertions Resource Authorization
Servers reject for its namespace only out of band
({{observe-before-enforce}}). A future extension can define
aggregate reporting like DMARC's {{RFC9990}}: a policy member naming
a reporting endpoint, a report format (observed issuers, match and
mismatch counts, time window), and delivery requirements. It is
deferred because reporting carries privacy and abuse considerations
that deserve their own document: a reporting endpoint learns which
Resource Authorization Servers a namespace's users sign in to,
concentrating the metadata discussed in {{privacy}}.

## Audience-Scoped Delegations

An `authorized_issuers` entry does not limit which Resource
Authorization Servers accept the issuer's assertions, so a
compromised but listed issuer can assert the namespace's users to any
consumer (Section 7.4 of {{TRUST-FRAMEWORK}}). A
future `permitted_audiences` entry member would let a Subject
Authority bound that blast radius by enumerating or pattern-matching
audiences. It is deferred because audience identifiers are
grant-profile-specific and the open-world deployments this mechanism
targets have no enumerable audience set. A design likely needs
audience patterns and a rule for its interaction with the
assertion's `aud` claim.

## Email Verification Protocol Bridge {#email-verification-protocol-bridge}

The Email Verification Protocol {{I-D.hardt-email-verification}}
defines a DNS TXT record at `_email-verification.{domain}` whose
`iss=` value names an authorized issuer for the namespace. A future
Trust Method (provisionally `email_verification_dns`) could let a
Resource Authorization Server honor those records without an
`_oauth-issuer-policy` record. It would add:

- a second record format;
- a different issuer-identifier shape: a bare hostname, yielding an
  HTTPS origin with no path; and
- different email-domain semantics: the email's raw domain part
  rather than the registrable domain.

It is deferred for that cost, and because
{{I-D.hardt-email-verification}} progresses on its own timeline.
Meanwhile, a deployment can publish both an `_oauth-issuer-policy`
record satisfying `domain_authorized_issuer` and its existing
`_email-verification` record for other consumers.

## Assertion Issuer Discovery (Client-Side) {#assertion-issuer-discovery-client-side}

The same DAI records could let a client discover, before any
assertion exists, which Assertion Issuer is authoritative for a
subject identifier's namespace. Given `alice@example.com`, a client
can:

- query `_oauth-issuer-policy.example.com`;
- retrieve the Issuer Authorization Policy; and
- resolve an authorized issuer's authorization server metadata to
  find its token endpoint.

Entry order carries no semantics, so a profiling document would
specify issuer selection. The use case is deferred because:

- It adds a second mental model: back-channel discovery versus
  verification at token exchange.
- Its query reveals the Subject Authority to DNS resolvers and to the
  policy host before any user interaction, a privacy concern
  distinct from verification.
- It is not on the Resource Authorization Server implementer's
  critical path.

A future specification can profile it with privacy guidance and
integration with OAuth Authorization Server Metadata {{RFC8414}} and
OpenID Connect Discovery {{OIDC-DISCOVERY}}.

# DNS-Based Domain-Authorized Issuer End-to-End Example

This appendix is non-normative.

The Subject Authority publishes a DAI record, an Assertion Issuer
issues an identity assertion, and the Resource Authorization Server
uses the record to verify that the issuer is authorized for the
asserted namespace.

## Cast

- **Subject Authority**, `example.com`. A small organization that owns
  its DNS but does not operate an authorization server capable of
  issuing identity assertions.
- **Assertion Issuer**, `https://idp.example.net`. A managed
  authorization server service `example.com` has contracted with.
- **Resource Authorization Server**, `https://api.resource.example`.
- **Client**, a backend SaaS integration.
- **End user**, Alice (`alice@example.com`).

## Publication

The Subject Authority publishes a single DNS TXT record:

~~~
_oauth-issuer-policy.example.com. IN TXT ( "v=oauth-issuer-policy1;"
    "authority=example.com;"
    "issuer=https://idp.example.net" )
~~~

The quoted segments form one record ({{dii-dns-record}}). No HTTPS
endpoint is operated on `example.com`.

The Resource Authorization Server publishes a Trust Policy that lists
`domain_authorized_issuer` with canonical lookup:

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

1. The Client, configured outside DAI to use `https://idp.example.net`
   for Acme users, authenticates Alice at that issuer and requests an
   ID-JAG with audience `https://api.resource.example` carrying
   Alice's email:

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

2. The Client posts to the Resource Authorization Server's token
   endpoint with `private_key_jwt` client authentication:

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

## Verification (Resource Authorization Server Side)

3. The Resource Authorization Server validates `private_key_jwt`
   client authentication, then the ID-JAG: signature (via
   `https://idp.example.net/.well-known/openid-configuration`
   JWKS), `aud`, `exp`, `iat`, replay protection.

4. The Resource Authorization Server evaluates the
   `domain_authorized_issuer` Trust Method.

   a. It extracts the Subject Authority from the top-level `email`
      claim (with `email_verified=true`): `example.com`.

   b. Applying the canonical lookup procedure ({{dii-lookup}}), it
      queries DNS TXT at `_oauth-issuer-policy.example.com` and
      parses the record published above.

   c. The `authority=example.com` directive matches and no `uri=` is
      present, so it constructs a virtual policy for `example.com`
      with one `authorized_issuers` entry for
      `https://idp.example.net`.

   d. The ID-JAG `iss` value `https://idp.example.net` matches
      the single entry's `issuer` value. Verification succeeds.

5. The Resource Authorization Server issues an access token in the
   response body.

## Migration Variant: Pointer Form

If `example.com` later wants to express validity windows, format
restrictions, or tenant binding, it can switch to the pointer form
without changing any consumer behavior:

~~~
_oauth-issuer-policy.example.com. IN TXT ( "v=oauth-issuer-policy1;"
    "authority=example.com;"
    "uri=https://oauth-issuer-policy.example.com"
    "/.well-known/oauth-issuer-policy" )
~~~

and publish the richer JSON document at that URL, the default URL on
its dedicated policy host, which also serves Resource Authorization
Servers that use the HTTPS-only lookup mode:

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

The example above uses an issuer identifier dedicated to Acme. Some
identity providers serve every tenant under one shared issuer (for
example, `https://accounts.shared.example`) and distinguish tenants
by the ID-JAG top-level `tenant` claim (Section 6.1 of {{ID-JAG}}). For these,
the `authorized_issuers[].tenant` member binds the authorization to
one tenant of the shared issuer.

Suppose Acme's tenant identifier at the shared issuer
`https://accounts.shared.example` is `acme-corp`. Acme publishes the
pointer form, pointing at this JSON:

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

Verification adds one check to the simple flow: besides matching
`iss`, the Resource Authorization Server requires the ID-JAG's
top-level `tenant` claim to equal `"acme-corp"`. An assertion from
`https://accounts.shared.example` with a different `tenant` value
(or no `tenant`) does not match this entry ({{dii-multi-tenant}}).

## Failure Variants

- A DNS SERVFAIL at `_oauth-issuer-policy.example.com` is
  classified as `indeterminate` ({{dii-failures}}). The Resource
  Authorization Server consults no HTTPS location; it returns
  `invalid_grant`.

- If `example.com` published no TXT record, the lookup would be
  Negative and the assertion rejected, even if a document existed at
  the default URL on `oauth-issuer-policy.example.com`: the TXT
  record is the opt-in.

- A wildcard record at `*.example.com`, which DNS uses to answer a
  query for `_oauth-issuer-policy.example.com` when no record exists
  at that name, would have to carry `authority=example.com` to be
  accepted. A wildcard
  with a different `authority=` is discarded; if no other recognized
  record remains, the response is `malformed` (Indeterminate) and
  the assertion is rejected.

- If `example.com` rotates its authorized Assertion Issuer, a
  Resource Authorization Server holding a cached virtual policy can
  keep accepting assertions from the old issuer until its cache
  expires. Short DNS TTLs during rotation shorten that window, and
  consumers enforce a local cache ceiling per {{dii-caching}}.

# Document History

This appendix is non-normative and will be removed before publication.
A number in parentheses is a closed issue in the
[issue tracker](https://github.com/mcguinness/draft-mcguinness-oauth-id-assertion-framework/issues)
that this document shares with {{TRUST-FRAMEWORK}}, which holds the
details of that change.

-01

  * Align failure handling, rollout guidance, and the one-object rule
    with the framework's limit of one namespace method per Trust
    Policy.
  * Use `example.com` and `example.org` as the example namespaces.
    The Public Suffix List has no rule for `.example`, so the
    framework rejects addresses under it
    (Section 4.5.1 of {{TRUST-FRAMEWORK}}).
  * Carry the framework's shared-infrastructure hosting guidance into
    Policy Hosts ({{third-party-policy-hosts}}).
  * Make the DNS TXT record an explicit opt-in with no HTTPS fallback;
    fetch HTTPS-only policies from the dedicated host
    `oauth-issuer-policy.{A}`; stop following redirects (#23).
  * Remove monitor mode: the `mode` member and `mode=` directive
    (#22).
  * An entry without `tenant` no longer matches an assertion that
    carries `tenant` (#26).
  * Allow at most one `domain_authorized_issuer` object per Trust
    Policy and 100 entries per published policy, and constrain
    narrowing extensions (#27).
  * Add the `key=` directive, which pins the signed-policy key and
    allows rollover (#24).
  * Bound every cache lifetime, and state the overall revocation
    window (#25).
  * Define signed-policy processing and register the
    `issuer-authorization-policy+jwt` media type here, moved from the
    framework (#21).
  * Sketch a federation-bound Issuer Authorization Policy as a
    non-normative future extension (#20).
  * Correct the relationship to the Email Verification Protocol, add
    related mechanisms, and gloss terms borrowed from the framework
    (#29).
  * Make the record ABNF normative, cap a signed policy's validity at
    24 hours, apply tenant matching under every grant profile,
    treat a record without the default `uri=` as Indeterminate under
    HTTPS-only lookup, and forbid query components in OAuth issuer
    identifiers (#34).
  * Retain the highest signed-policy `iat` for 24 hours; publish
    `key=` with a critical `signed_policy`; recommend DNSSEC, not the
    pointer form, against DNS compromise; forbid userinfo in `uri=`
    (#46).
  * Stop using a cached policy once a DNS response withdraws the
    HTTPS-only opt-in.
  * Require each new signed policy to carry a later `iat` than every
    earlier one for the same Subject Authority.
  * Editorial changes for readability.

-00

  * initial draft
