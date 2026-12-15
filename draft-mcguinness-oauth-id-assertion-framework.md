---
title: "OAuth Identity Assertion Trust Framework"
abbrev: "Identity Assertion Trust Framework"
docname: draft-mcguinness-oauth-id-assertion-framework-latest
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
  - trust policy
  - authority delegation

stand_alone: true
pi: [toc, sortrefs, symrefs]

author:
  -
    name: Karl McGuinness
    organization: Independent
    email: public@karlmcguinness.com

normative:
  RFC6749:
  RFC7519:
  RFC7521:
  RFC7523:
  RFC8414:
  RFC9493:
  RFC9700:
  RFC9111:
  RFC5891:
  RFC8126:
  ID-JAG:
    title: "Identity Assertion JWT Authorization Grant"
    target: https://datatracker.ietf.org/doc/draft-ietf-oauth-identity-assertion-authz-grant/
    date: false
  PSL:
    title: "Public Suffix List"
    target: https://publicsuffix.org/
  UTS46:
    title: "Unicode IDNA Compatibility Processing (Unicode Technical Standard #46, Revision 36)"
    target: https://www.unicode.org/reports/tr46/tr46-36.html
    author:
      - org: Unicode Consortium
    date: 2026-08-31

informative:
  OIDF-FEDERATION:
    title: "OpenID Federation 1.1"
    target: https://openid.net/specs/openid-federation-1_1.html
    date: 2026-05-05
  RFC5321:
  RFC6530:
  RFC7009:
  RFC7033:
  RFC9989:
  RFC7662:
  RFC7515:
  OIDC-DISCOVERY:
    title: "OpenID Connect Discovery 1.0"
    target: https://openid.net/specs/openid-connect-discovery-1_0.html
  DAI:
    title: "OAuth Domain-Authorized Issuer Trust Method"
    target: https://datatracker.ietf.org/doc/draft-mcguinness-oauth-domain-authorized-issuer/
    date: false
  FEDERATION:
    title: "OpenID Federation Trust Methods for Identity Assertion Grants"
    target: https://datatracker.ietf.org/doc/draft-mcguinness-oauth-id-assertion-federation/
    date: false
  I-D.ietf-oauth-identity-chaining:
    title: "OAuth Identity and Authorization Chaining Across Domains"
    target: https://datatracker.ietf.org/doc/draft-ietf-oauth-identity-chaining/
    date: false
  NOAUTH:
    title: "nOAuth: How Microsoft OAuth Misconfiguration Can Lead to Full Account Takeover"
    target: https://www.descope.com/blog/post/noauth
    author:
      - org: Descope
    date: 2023-06-20

---

--- abstract

This document defines how an OAuth authorization server publishes
and enforces its requirements for trusting the issuer of an
Identity Assertion JWT Authorization Grant (ID-JAG). An issuer can
sign a grant containing any email address. Verifying the signature
alone cannot establish whether the domain owner authorized the
issuer to assert identities in that domain.

The server publishes a JSON Trust Policy that lists the checks it
requires. At the token endpoint, the server rejects the grant
unless at least one check in each listed category succeeds.
Companion specifications define checks for federation membership
and authorization by the domain owner.

--- middle

# Introduction

Two identity providers belong to the same federation. Both can sign
a grant for `alice@example.com`. The owner of `example.com` has
authorized only one of them. How can the server receiving the grant
tell which one?

The Identity Assertion JWT Authorization Grant (ID-JAG) {{ID-JAG}}
is a profile of the JWT bearer grant {{RFC7523}}. A client presents
an identity assertion from one authorization server to another,
the Resource Authorization Server. {{I-D.ietf-oauth-identity-chaining}}
describes how the assertion crosses domains. The Resource
Authorization Server decides whether it trusts the issuer for the
subject of the assertion.

Customers often prove control of their domains and configure their
identity providers separately at each Resource Authorization Server.
When a customer changes providers, each server needs an update.
A shared provider adds another question. Which of its tenants
speaks for the customer's domain?

Getting this wrong can link an assertion to someone else's account.
In the nOAuth attack {{NOAUTH}}, an attacker set an email address
on a user in the attacker's tenant. An application used that
address to link accounts.

With this framework, the domain owner can publish its choice of
issuers and tenants once. Each Resource Authorization Server can
check that choice when it receives a grant and still apply its own
account-linking rules ({{scope-of-namespace-authorization}}).

## Overview {#overview}

For Alice's grant, the Resource Authorization Server needs two
pieces of evidence.

- **Issuer authentication.** The server verifies that the issuer
  named by `iss` belongs to a federation it accepts and that the
  signature verifies under a key the federation binds to that issuer.
- **Namespace authorization.** The server checks whether the owner
  of `example.com`, the Subject Authority, authorizes that issuer.
  Under {{DAI}}, the Subject Authority publishes an Issuer
  Authorization Policy through DNS, optionally pointing to an
  HTTPS document.

The Resource Authorization Server publishes its own Trust Policy.
It names the checks the server requires, so the server can accept
issuers it has never configured individually. In this example,
both checks must succeed.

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
      "trust_anchors": ["https://federation.example.org"]
    },
    {
      "method": "domain_authorized_issuer"
    }
  ]
}
~~~

Both providers pass the federation check. Only the provider
listed by `example.com` passes the domain check. The server rejects
the other provider's grant with `invalid_grant`, even if it contains
`email_verified` set to `true`.

## Documents in the Family and Scope {#family}

This document defines the trust model ({{delegation-model}}), the
policy format ({{trust-policy-document}}), and the token endpoint
procedure ({{rasp}}). Two companion specifications define the
Trust Methods in the example.

- {{DAI}} defines `domain_authorized_issuer` and the Issuer
  Authorization Policy that the domain owner publishes. The
  exchange in {{example-agent-platform}} uses this method alone.
- {{FEDERATION}} defines `openid_federation` for issuers. It also
  defines `openid_federation_client` for recognizing the client
  that presents the assertion.

This document binds the framework to ID-JAG ({{id-jag-profile}}).
It requires a verification key bound to `iss`, restricts the claims
used to identify the subject, and requires `email_verified` to be
true when the server uses `email`. Other grant profiles need their
own binding and an entry in the Trust Policy ({{rasp}} step 2).

The `email` extraction procedure covers users. Other formats can
support workloads and agents ({{iana-authority-registry}}). The
framework does not establish authority to attest to attributes such
as employment or professional qualifications. If an assertion
includes such an attestation, the issuer checks still apply to
its namespace-bound subject.

## Relationship to Existing Mechanisms

WebFinger {{RFC7033}} and OpenID Connect Discovery
{{OIDC-DISCOVERY}} help a client find an issuer before
authentication. This framework helps a Resource Authorization
Server evaluate the issuer of a grant it has received.
{{DAI}} §Following Existing DNS Authority Patterns compares the
domain check with other uses of DNS.

## Conventions

{::boilerplate bcp14-tagged}

# Terminology {#terminology}

This document uses OAuth 2.0 terminology {{RFC6749}}. The following
terms distinguish the parties, their policies, and the evidence a
server evaluates.

Resource Authorization Server:
: The OAuth authorization server that receives an identity assertion
  as a grant, evaluates its Trust Policy, and issues access tokens
  for a protected resource.

Identity assertion:
: A signed statement about a subject that a client presents as an
  authorization grant, typically a JSON Web Token (JWT) {{RFC7519}}.

Assertion Issuer:
: The service that issues the identity assertion. The JWT `iss`
  value is its `issuer` in {{RFC8414}} and {{OIDC-DISCOVERY}}
  metadata and its Entity Identifier in {{OIDF-FEDERATION}}.
  One party, such as an agent platform, can act as both Assertion
  Issuer and client.

Grant profile:
: The OAuth specification governing how a client presents the
  assertion as a grant, such as {{ID-JAG}}.

Subject Identifier:
: A value that identifies the subject in a named format, such as
  `email` {{RFC9493}}. The grant profile binding ({{bindings}})
  designates the claim that carries it.

Subject Authority:
: The party that can authorize issuers to assert identities in a
  namespace. The term also denotes that party's identifier. For
  `email`, this is the registrable domain.

Trust Policy:
: The Identity Assertion Issuer Trust Policy, a JSON document in
  which a Resource Authorization Server states its trust
  requirements ({{trust-policy-document}}).

Trust Method:
: A registered procedure for evaluating evidence in one category
  ({{trust-methods}}). A Trust Policy names the methods to apply.

Issuer Authorization Policy:
: The document in which a Subject Authority lists the issuers it
  authorizes. Each namespace authorization method defines the
  format, publication channel, and integrity protection.

Consumer:
: A party that retrieves and processes either policy. This includes
  a client discovering the server's requirements and a Resource
  Authorization Server evaluating an assertion. Unless stated
  otherwise, requirements for consumers apply to both.

Decision-affecting member:
: A policy member that can affect acceptance of an assertion.
  Registered members are decision-affecting unless their registration
  says otherwise or they serve only to record publication time or
  carry a signature over other members.

# Trust Model {#delegation-model}

A Trust Method answers one question about a party to the exchange.
Its **evidence** is the information it evaluates, such as a
federation trust chain or an Issuer Authorization Policy. Its
**evidence source** is the trust anchor, registry, publication
channel, or local configuration from which the server accepts that
evidence.

The Resource Authorization Server publishes or configures the
sources it accepts. For example, it can trust a federation anchor
without knowing every member in advance. The following rules apply
both to Trust Method specifications and to the server's decision
in {{rasp}}.

## Trust Method Categories {#trust-method-categories}

Each registered Trust Method belongs to exactly one category
({{iana-trust-methods-registry}}). This document defines two
categories for evaluating the Assertion Issuer.

`issuer_authentication`
: Is the issuer identified by `iss` an authentic member of an
  ecosystem the server recognizes?

`subject_namespace_authorization`
: Has the Subject Authority authorized this issuer to assert
  identities in the subject's namespace?

Deployments that accept assertions about namespace-bound subjects
SHOULD list a `subject_namespace_authorization` method. A Trust
Policy MUST NOT list more than one object in that category, even
if the objects name different methods. Such a policy is malformed
({{rasp}} step 1).

Other specifications MAY register additional categories
({{iana-trust-method-categories-registry}}). For example,
{{FEDERATION}} registers `client_recognition` to evaluate the
client presenting the assertion.

## Cross-Category Combination Rule {#combination-rule}

The server applies two rules ({{rasp}} step 4).

- **Across categories (AND).** Every category in the policy must pass.
- **Within a category (OR).** At least one listed method must succeed.

When the policy lists a namespace method, that method must succeed
because it is the only method in its category.

Satisfying one category MUST NOT be treated as satisfying another.
Federation membership alone cannot establish authority over a
domain. A domain's policy establishes only the facts it attests
about the issuer.

### Category Applicability {#category-applicability}

The server selects the policy independently of the assertion
({{rasp}} step 1). The assertion MUST NOT be able to waive any
category in that policy. For example, omitting the Subject
Identifier when the policy requires namespace authorization causes
rejection in {{rasp}} step 3.

Trust Method specifications MUST NOT make a category's
applicability depend on properties of the assertion. Rules based
on those properties can impose additional restrictions
({{subject-use}}).

A Trust Method specification MUST NOT define a published state
that lets an unauthorized issuer satisfy the category. For
example, a Subject Authority cannot waive the server's requirement
by publishing a monitoring mode ({{applicability-bypass}}).

## Multiple Evidence Sources Within a Category {#multiple-sources}

A Resource Authorization Server MAY accept evidence from multiple
sources in one category. The category determines how a method can
choose among them.

For `subject_namespace_authorization`, the Trust Method
specification MUST define a deterministic selection rule
({{unverified-claim}}).

- The rule names its inputs, which can be a claim, a header, a
  request parameter, or a fixed tuple of values.
- The same inputs always select exactly one evidence source or
  produce the same failure. The presence, absence, or value of
  any other input cannot affect the result.
- The rule admits no preference order or fallback among candidates.

If evaluation of the selected source fails or is Indeterminate,
the Resource Authorization Server MUST NOT try a different source
within that method ({{exception-handling}}).

For `issuer_authentication`, the policy trusts every listed source
equally. A Trust Method specification MAY accept evidence from any
of them. For example, `openid_federation` accepts a chain to any
listed trust anchor ({{FEDERATION}}).

## Lookup States and Fail-Closed {#exception-handling}

A lookup establishes what evidence is available. The method then
decides what that evidence establishes about the party it evaluates.
For example, a server can retrieve a valid policy that denies the
issuer authority over a domain.

### Lookup States

A Trust Method specification MUST map every lookup outcome to
exactly one of the following states and enumerate the signals on
its publication channel that produce each state.

**Affirmative**
: The authoritative channel supplied well-formed evidence. Its
  signature, if applicable, verifies and its validity bounds hold
  at evaluation time. The server evaluates the evidence, including
  any validity bounds on individual entries.

**Negative**
: The publication channel authoritatively reports that evidence is
  absent. For a method with multiple publication channels for the
  same source, every channel the lookup procedure consults must
  authoritatively report no authorization for the result to be
  Negative.

**Indeterminate**
: The lookup established neither of the above. This includes a
  failure to retrieve the evidence or to validate it as a whole,
  including its signature and validity bounds. The server learns
  nothing about the publishing party's intent.

A Trust Method specification MAY define an explicit denial. For a
`subject_namespace_authorization` method, a published denial MUST
map to an Affirmative retrieval of evidence that does not authorize
the issuer. Other methods specify whether a denial maps to Negative
or to an Affirmative retrieval that denies authorization.

### Fail-Closed Requirements {#fail-closed-requirements}

Before deciding whether to accept the assertion, the Resource
Authorization Server MUST assign each lookup exactly one state.
It MUST fail closed on Negative and Indeterminate results. Neither
satisfies the method. The combination rule ({{combination-rule}})
determines the effect on the category.

Trust Method specifications MUST NOT allow a server to treat an
Indeterminate result as Affirmative. During a transient
Indeterminate result on the live channel, the server MAY rely on
previously cached Affirmative evidence within the method's
stale-serving bound. Repeated Indeterminate results MUST NOT
extend the cache lifetime beyond the method's stated maximum.
Once that evidence expires, a live lookup that remains
Indeterminate cannot satisfy the method.

# Trust Policy

## Metadata Publication {#metadata-publication}

The Resource Authorization Server advertises the location of its
Trust Policy in its authorization server metadata {{RFC8414}}.

`identity_assertion_trust_policy_uri`
: OPTIONAL. HTTPS URI of the Trust Policy document.

If the server uses different policies for different clients, it
publishes the policy for clients with no prior relationship.
{{FEDERATION}} defines how the server selects a policy based on
client authentication. How a registered client learns its own
policy is out of scope.

The following example shows the relevant metadata.

~~~ json
{
  "issuer": "https://api.resource.example",
  "token_endpoint": "https://api.resource.example/token",
  "grant_types_supported": [
    "urn:ietf:params:oauth:grant-type:jwt-bearer"
  ],
  "authorization_grant_profiles_supported": [
    "urn:ietf:params:oauth:grant-profile:id-jag"
  ],
  "identity_assertion_trust_policy_uri":
    "https://api.resource.example/trust-policy"
}
~~~

### Retrieving the Trust Policy

A consumer retrieves the document with an HTTP GET over HTTPS
with TLS server authentication.

- The final response MUST have status 200 and a media type of
  `application/json` or a type with the `+json` suffix.
- The consumer MUST follow redirects up to a limit of five hops.
  Each target MUST use HTTPS and MUST have the same origin as the
  advertised URI. A change of origin or a sixth redirect causes
  retrieval to fail.
- Retrieval also fails on any other status, TLS failure, an
  unparseable body, or a body larger than the consumer's size
  limit. That limit MUST allow at least 64 KiB.

The consumer MUST NOT act on a policy it could not retrieve and
validate. A retrieval failure gives the consumer no information
about whether the policy would allow an assertion.

## Trust Policy Document {#trust-policy-document}

The Trust Policy is an unsigned JSON object ({{integrity}}).
The example in {{overview}} is the policy at the URI advertised
in {{metadata-publication}}.

Consumers apply the following rules to the document.

- They MUST reject a policy if a required member is missing or
  has the wrong JSON type.
- They MUST reject duplicate member names at any level.
- They MUST ignore unrecognized members unless `crit` names them
  ({{critical-members}}).

The policy MAY include `crit`. {{iana-trust-policy-members-registry}}
lists the registered members.

### Members

`resource_authorization_server`
: REQUIRED. The Resource Authorization Server's issuer identifier.
  It MUST exactly match the `issuer` value in the server's metadata
  {{RFC8414}}.

`authorization_grant_profiles_supported`
: REQUIRED. A JSON array of grant profile identifiers as defined
  in {{ID-JAG}} §7.2. If the server's metadata includes the
  parameter of the same name, every identifier in the policy MUST
  also appear in that parameter.

`subject_identifier_formats_supported`
: OPTIONAL. A JSON array of accepted Subject Identifier format
  names from {{RFC9493}} or other specifications. The list applies
  to all Trust Methods. A method MAY further restrict the formats
  it evaluates.

`issuer_trust_methods`
: REQUIRED. A non-empty JSON array of Trust Method objects
  ({{trust-methods}}). The Assertion Issuer has to satisfy the
  combination rule ({{combination-rule}}) using only the methods
  listed here. Only `issuer_authentication` and
  `subject_namespace_authorization` methods belong in this array.
  A method from any other category is malformed here. Local policy
  can impose additional requirements ({{downgrade}}).

## Trust Methods {#trust-methods}

### Trust Method Object Structure {#trust-method-structure}

A Trust Method object is a JSON object with a string member `method`
whose value is a registered identifier
({{iana-trust-methods-registry}}). The method defines its other
members. An object is malformed if a required member is missing,
has the wrong type, or violates a constraint on its value.
Consumers ignore unrecognized members of a recognized object.

An unknown method has different consequences for discovery and
enforcement.

- A client discovering capabilities MAY skip objects it does
  not recognize.
- A Resource Authorization Server evaluating a grant MUST reject
  the assertion if any object is unrecognized or malformed
  ({{rasp}} step 1).

### Requirements on Trust Method Specifications {#trust-method-spec-requirements}

A Trust Method specification MUST define the following.

- **Registration.** Give the method identifier, category, and
  parameters. Specify each parameter's JSON type and whether it
  is REQUIRED or OPTIONAL.
- **Evaluation.** Identify the evidence and give a precise
  procedure for deciding whether the issuer satisfies the method
  for the subject. If the category evaluates another party, give
  the procedure for that party.
- **Source selection.** For a namespace method, specify the
  deterministic mapping from Subject Identifier to Subject
  Authority ({{multiple-sources}}).
- **Lookup outcomes.** Map retrieval and evaluation results to
  the states in {{exception-handling}} and identify which
  conditions fail closed.
- **Caching.** Bound evidence lifetimes, including any stale use
  during an Indeterminate lookup, or state that the method
  caches nothing.
- **Signed evidence.** Bind the signer and verification key to the
  party whose authority the evidence represents through a channel
  independent of the signed evidence. A party that controls the
  evidence or its delivery channel must be unable to substitute
  either the signer or the key.

Evidence about an Assertion Issuer MUST identify the party whose
authority it represents, the Assertion Issuer, the claim type or
scope covered, and any applicable validity bounds.

### Subject Namespace Authorization Methods {#subject-namespace-authorization-methods}

These methods use evidence from the Subject Authority itself,
typically published under its domain through DNS or HTTPS. The
Subject Authority lists each issuer directly. An authorized issuer
cannot delegate that authority to another issuer
({{scope-of-namespace-authorization}}). {{DAI}} defines one such
method.

## Subject Authority Determination {#subject-authority-determination}

Determining the Subject Authority has two steps: identify which
registered Subject Identifier format the assertion carries, then apply
that format's extraction procedure. A Resource Authorization Server
does both whenever it uses a namespace-bound Subject Identifier: when
a `subject_namespace_authorization` method evaluates it, or under the
local-policy exception of {{subject-use}}. An extraction failure
rejects the assertion only in the first case. Under the local-policy
exception the server discards the identifier and evaluates the rest
of the assertion as usual. The grant-profile binding
({{bindings}}) designates which claim conveys the Subject Identifier
and thus which format applies. A format is "used by the assertion"
when the designated claim for that format is present. If the
designated claim maps to no format registered in
{{iana-authority-registry}}, the assertion yields no
Subject Authority, the `subject_namespace_authorization` category
cannot be evaluated, and processing follows {{rasp}} step 3.

Extraction procedures are registered in {{iana-authority-registry}};
this document registers the `email` extraction as the initial entry.
Future specifications can register further formats without changing
the rest of the framework, once a grant-profile binding designates
the claim that carries the format ({{bindings}}).

Initial extractions:

`email`
: The Subject Authority is derived from the assertion's top-level
  `email` claim. That claim MUST be accompanied by a top-level
  `email_verified` claim with the boolean value `true`. If the
  `email_verified` claim is absent or has any value other than
  `true`, consumers MUST treat the `email` Subject Identifier as
  invalid for Subject Authority determination and MUST reject the
  assertion when `email` is the Subject Identifier being evaluated.
  Consumers MUST NOT treat an unverified `email` claim as though the
  assertion carried no Subject Identifier.

  The domain is the substring after the single `@`. Consumers MUST
  reject an `email` claim value that does not contain exactly one `@`
  character or whose domain part is empty. This document uses this
  single-`@` rule, not the full {{RFC5321}} Mailbox grammar. Quoted
  local-parts and other forms that do not reduce to a single unquoted
  `@` are out of scope for the `email` extraction. The local-part is
  not used. A trailing dot on the domain is removed.

  The domain is converted to A-label form ({{RFC5891}}) by UTS #46
  `ToASCII` processing {{UTS46}} with these flags:

  - `Transitional_Processing=false` (nontransitional processing).
    Transitional processing is deprecated in UTS #46.
  - `IgnoreInvalidPunycode=false`
  - `UseSTD3ASCIIRules=true`
  - `CheckHyphens=true`
  - `CheckBidi=true`
  - `CheckJoiners=true`
  - `VerifyDnsLength=true`

  Consumers MUST reject a domain for which `ToASCII` reports an
  error. `UseSTD3ASCIIRules` rejects characters not valid in host
  names, such as `_`, which an email domain does not need. These
  flags pin one mapping, so that two consumers compute the same
  A-label. Transitional processing or IDNA2003 maps some characters,
  such as U+00DF, differently and would select a different Subject
  Authority.

  The A-label domain is then normalized to its registrable domain
  ("eTLD+1") by applying the Public Suffix List matching algorithm
  {{PSL}}, including its wildcard `*` and exception `!` rules. The
  Subject Authority is the shortest suffix of the domain that is one
  label longer than the longest matching public suffix. Consumers
  MUST use both the ICANN and PRIVATE divisions of the list. A
  delegated namespace listed in the PRIVATE division, such as
  `team.example-pages.example`, resolves to that namespace. Using
  only the ICANN division would compute a coarser Subject Authority
  and query a different name.

  The result is compared using case-insensitive ASCII comparison of
  A-labels. Consumers MUST reject an email whose domain is itself a
  public suffix (no registrable domain exists). Consumers MUST also
  reject an email whose domain no rule of the list matches, so that
  only the algorithm's default `*` rule would apply, such as a domain
  under a top-level domain that the list does not include (for
  example, `corp.internal`).

Subject Authority extraction MUST be exact-match: wildcard, suffix,
regular-expression, and substring matching against Subject Authority
values are forbidden unless explicitly specified by the relevant
Subject Identifier format's extraction procedure.

### Public Suffix List Versioning {#psl-versioning}

No IETF standard defines how to derive a registrable domain from a
DNS name. The IETF
DBOUND working group studied administrative (organizational)
boundaries in the DNS and concluded without a standard. The Public
Suffix List is the de facto mechanism, and browsers use it for
cookie same-site rules. DMARC, however, replaced its use of the list
with a DNS tree walk in {{RFC9989}} (Section 4.10). This framework
knowingly inherits the PSL's limitations. Whether a DNS tree walk
suits Subject Authority determination is left to future work.

The PSL {{PSL}} is updated continuously, and snapshots taken at
different times can yield different registrable domains for the same
email. The Subject Authority is the DNS name queried. So two Resource
Authorization Servers using different PSL snapshots can compute
different Subject Authorities for the same assertion, query
different names, and reach different decisions. While a label's
public-suffix status is changing, this divergence is a
deterministic-source-selection hazard ({{multiple-sources}}) and a
security consideration, not merely an operational one. Consumers
SHOULD use a snapshot of the {{PSL}} no older than 30 days.

The determinism that this framework claims holds for a given
computed Subject Authority. Parties that require identical Subject
Authority computation across verifiers, such as a Subject Authority
and the Resource Authorization Servers that consume its policy,
SHOULD agree on, or pin, a PSL snapshot. Subject Authorities SHOULD
monitor PSL changes affecting their namespace.

### Subdomain Authority {#subdomain-authority}

The registrable-domain default prevents an attacker who controls a
subdomain, for example through subdomain takeover, from overriding
the record at the registrable domain. A future subdomain-exact
variant would require explicit delegation from the registrable-domain
authority.

## Critical Members {#critical-members}

The Trust Policy MAY include a `crit` member. It is a JSON array of
strings naming other members of the same document whose correct
processing is REQUIRED for safe interpretation. A Trust Method
specification MAY adopt this mechanism, with the rules of this section,
for the policy documents it defines (for example, {{DAI}}).

A consumer that does not recognize, or does not implement processing
for, any member named in `crit` MUST reject the document as malformed.
`crit` names members of the object that carries it, not members of
nested objects.

When present, `crit` MUST be a non-empty array of strings. Each
string SHOULD name a member that is present in the document. A
consumer MUST reject the document if `crit` is present but not a
non-empty array of strings, and MUST reject if `crit` names `crit`
itself. JWS uses the same fail-closed pattern for critical header
parameters ({{RFC7515}} Section 4.1.11).

This document defines `crit` but names no member critical by
default. Defining it here lets a future extension mark a new
decision-affecting member critical and have already-deployed
consumers honor it, as {{FEDERATION}} does for
`client_trust_methods`.

# Trust Policy Processing

The Trust Policy governs whether an Assertion Issuer's identity
assertion is acceptable to the Resource Authorization Server. It is
necessary but not sufficient: it does not, by itself, authorize any
particular access, scope, role, or attribute. Local policy decides
which scopes an accepted assertion receives and how its subject is
linked to an account, within the limits of {{subject-use}}.

## Client Processing {#client-processing}

A client that wants to obtain an identity assertion JWT for a Resource
Authorization Server:

1. Discovers the Resource Authorization Server metadata {{RFC8414}}.

2. Confirms that the authorization server metadata lists the desired
   grant profile in `authorization_grant_profiles_supported`
   ({{ID-JAG}} §7.2).

3. Fetches the `identity_assertion_trust_policy_uri` document.

4. Determines whether an available Assertion Issuer can satisfy the
   Trust Method combination rule in {{rasp}}.

5. Determines whether the Assertion Issuer can produce a Subject
   Identifier in a format listed in
   `subject_identifier_formats_supported`, if that member is present,
   and required by the applicable grant profile.

6. Requests an identity assertion JWT from the selected Assertion
   Issuer.

The client MUST NOT treat the Trust Policy as a guarantee that a
particular assertion will be accepted.

## Resource Authorization Server Processing {#rasp}

The Resource Authorization Server applies the rules in
{{delegation-model}} in five steps. A category specification can
change when its checks run and which error takes precedence, as
{{FEDERATION}} does for client recognition.

When evaluating an identity assertion JWT presented in a token
request, the Resource Authorization Server MUST:

1. **Select and validate the policy.** Select and parse the
   Trust Policy that applies to the token request.
   A Resource Authorization Server that holds more than one Trust
   Policy never selects one from a claim in the assertion
   ({{category-applicability}}). An extension, such as {{FEDERATION}},
   can define selection from authenticated properties of the request.
   Any other request gets the policy that applies without regard to
   those properties, such as the one the Resource Authorization
   Server publishes ({{metadata-publication}}). If the policy document
   is malformed, reject the assertion.

   Partition the Trust Method objects in `issuer_trust_methods`,
   and in any other Trust Policy member that lists Trust Method
   objects, by category ({{trust-method-categories}}). A
   method listed in the wrong member is malformed
   ({{trust-policy-document}}). The Resource Authorization Server
   MUST reject the assertion if any object in such a member is not
   recognized, is malformed, or cannot be assigned to a category it
   knows. Silently ignoring the object would evaluate a strict
   subset of the requirements the operator declared: a fail-open
   category downgrade.

2. **Validate the assertion.** Validate it under the grant profile
   ({{RFC7521}}, {{RFC7523}}, {{ID-JAG}}). The verification key MUST
   be bound to the `iss` value independently of the assertion,
   through the `jwks_uri` in that issuer's metadata (located per
   {{ID-JAG}} §7.1, including its fallback to OpenID Connect
   Discovery), local configuration for that issuer, or a key source
   authenticated by a Trust Method satisfied in step 4. A key
   or key location in the assertion's JOSE header, such as `jwk`,
   `jku`, or `x5u`, satisfies this only when one of those sources
   authenticates it. This strengthens {{ID-JAG}} §4.4.1, which only
   recommends `jwks_uri`.

   A Trust Method MAY constrain the source of the verification key.
   For example, `openid_federation` requires a federation-resolved
   key set ({{FEDERATION}}). Such a method MUST NOT be treated as
   satisfied in step 4 unless the assertion signature verifies under a
   key it permits. A signature verified only under an
   unconstrained source, such as
   the `iss` URL's authorization server metadata, does not satisfy
   it. Signature verification can therefore complete in step 4, once
   the method's key source is resolved.

   Verify that the applicable grant profile has a binding
   ({{bindings}}) and is listed in
   `authorization_grant_profiles_supported`. If
   `subject_identifier_formats_supported` is present and the
   assertion uses a Subject Identifier format, verify that the format
   is listed, unless the applicable grant profile defines a different
   format selection rule.

3. **Determine the Subject Authority when required.** When the
   policy lists a `subject_namespace_authorization` method:

   - The assertion MUST carry a Subject Identifier from which a
     Subject Authority can be determined per
     {{subject-authority-determination}} or an equivalent
     registry. If the assertion carries no such Subject
     Identifier, or no Subject Authority can be determined, the
     Resource Authorization Server MUST reject the assertion.
   - The Resource Authorization Server MUST NOT treat the
     `subject_namespace_authorization` category as inapplicable
     because the assertion omits a Subject Identifier.

   If the policy lists no such method, {{subject-use}} governs any
   use or disclosure of a namespace-bound Subject Identifier.

4. **Evaluate the Trust Methods.** Apply {{combination-rule}} to
   the Assertion Issuer identified by `iss` and any other party a
   listed category evaluates.

   Each category present in the partitioned policy is applicable to
   every assertion evaluated under this policy, and nothing in the
   assertion can waive it ({{category-applicability}}). For each
   present category, the party that the category evaluates, which
   for the categories this document defines is the Assertion
   Issuer, MUST satisfy at least one Trust Method from that
   category.

   Local policy MAY require satisfaction of additional Trust
   Methods for specific clients, subjects, or scopes.

5. **Resolve the subject and decide access.** Observe the limits
   in {{subject-use}}. Apply local policy (account linking, consent,
   authorization, risk) and the applicable grant profile's
   sender-constraining. This document specifies neither.

Client authentication that the grant profile requires SHOULD be
completed before step 2, so that unauthenticated requests cannot
cause the fetches that steps 2 and 4 perform. Every fetch in this
processing follows {{outbound-fetches}}.

Rejection at any of steps 1 through 4 MUST result in an OAuth
`invalid_grant` error unless another error is defined by the
applicable grant profile, by the specification of a category that
the Trust Policy lists, or by the Trust Method that failed. This rule
covers a malformed Trust Policy (step 1) and an unlisted grant
profile (step 2). Detailed trust-evaluation failure state MUST NOT be
returned to public clients in the OAuth error response. That state is
a reconnaissance target.

A specification that registers a new Trust Method category states
where in this procedure its checks run, how its errors rank against
those defined here, and how its Trust Methods select among the
evidence sources a Trust Policy lists ({{multiple-sources}}).

### Use of Subject Identifiers {#subject-use}

Whatever categories the policy lists, the Resource Authorization
Server MUST identify the subject, for subject resolution, account
linking, and authorization, only by issuer-scoped identifiers or
by the Subject Identifier that a
`subject_namespace_authorization` method evaluated in step 4,
unless local configuration trusts the Assertion Issuer for
another subject claim. That exception does not apply to a
namespace-bound Subject Identifier that no namespace method
evaluated: the rule below for policies without a namespace method applies.

Issuer-scoped identifiers are `iss` and `sub`, with `tenant`
when the assertion carries it ({{ID-JAG}} §6.3). Claims such as
`aud_sub` and `sub_id` ({{ID-JAG}} §3.1) are outside the
namespace check. An account linked by `email` MUST be linked on
the address with its full domain in the A-label form that
{{subject-authority-determination}} computes, not on the
registrable domain or the result of any other Unicode mapping.

When the namespace category is present but cannot be evaluated, the
Resource Authorization Server MUST NOT consume any subject or
identity claim from the assertion for account linking,
authorization, or subject resolution.

When the policy lists no `subject_namespace_authorization`
method and the assertion carries a namespace-bound Subject
Identifier, the Resource Authorization Server MUST NOT use that
Subject Identifier for subject resolution, account linking, or
authorization, or convey it as an attribute of the subject, such
as in an issued token or at consent, unless local policy
independently establishes that the Assertion Issuer has
authority over the subject namespace. The rest of the assertion
is evaluated as usual. A namespace-bound Subject
Identifier is one whose format has a registered Subject
Authority extraction procedure ({{iana-authority-registry}}), so
the Resource Authorization Server can recognize one without
running a namespace method. Federation membership alone does not
establish authority over a particular subject namespace.

The table summarizes these rules for an assertion that passes the
other checks. The table is non-normative. "Namespace method" means
a `subject_namespace_authorization` method. Step 2 checks the
format against `subject_identifier_formats_supported` first, when
that member is present and the grant profile defines no different
format selection rule.

| Namespace method in the policy | The assertion carries | The assertion | Identifiers the server may use for the subject |
|-|-|-|-|
| Yes | A Subject Identifier for which the `subject_namespace_authorization` category is satisfied | Continues to step 5 | Issuer-scoped identifiers and the evaluated Subject Identifier |
| Yes | No Subject Identifier, or one from which no Subject Authority can be determined, such as an `email` whose `email_verified` is not `true` | Rejected (step 3) | None |
| Yes | A Subject Identifier with a determined Subject Authority, but the `subject_namespace_authorization` category is not satisfied ({{combination-rule}}) | Rejected (step 4) | None |
| No | No namespace-bound Subject Identifier | Continues to step 5 | Issuer-scoped identifiers |
| No | A namespace-bound Subject Identifier, and local policy establishes that the Assertion Issuer has authority over its namespace | Continues to step 5 | Issuer-scoped identifiers, and the Subject Identifier if its extraction succeeds |
| No | A namespace-bound Subject Identifier, otherwise | Continues to step 5 | Issuer-scoped identifiers; the Subject Identifier is neither used nor conveyed |
| Either | Another subject claim that is not namespace-bound, such as `aud_sub` or `sub_id` | As in the other rows | That claim only when local configuration trusts the Assertion Issuer for it |

## Outbound Fetches {#outbound-fetches}

Evaluating Trust Methods makes the Resource Authorization Server
fetch resources at locations an attacker can choose:

- the Assertion Issuer's metadata and key sets; and
- the evidence each Trust Method retrieves, at locations that the
  assertion or other evidence names, such as a policy document named
  by a Subject Authority that the attacker controls ({{DAI}}).

Each redirect hop is a separate fetch under these rules. For every
such fetch, the Resource Authorization Server:

- MUST NOT connect to an address that is private-use, loopback,
  link-local, unique-local, or otherwise not globally routable,
  unless local configuration explicitly permits that address range,
  for example for a deployment whose internal resolver maps public
  names to private addresses;
- MUST connect to the address it checked rather than resolving the
  name again, so that a DNS answer that changes between the check
  and the connection cannot redirect the fetch;
- MUST apply a timeout to each fetch and MUST bound response sizes;
  and
- MUST bound the number of fetches one token request can cause; a bound
  of no more than 20 is RECOMMENDED. A lookup that would exceed the
  bound is Indeterminate.

Trust Method specifications MAY add requirements; for example,
{{DAI}} forbids following redirects for policy fetches.

# Grant Profile Bindings {#bindings}

This section defines the binding for ID-JAG ({{id-jag-profile}}),
the only grant profile to which this document applies.
Other assertion-bearing grant profiles would supply analogous
bindings, naming their grant profile identifier, their Subject
Identifier-bearing claim, and any profile-specific JWT claims that
participate in Trust Method evaluation. A binding under which a
`subject_namespace_authorization` method can apply MUST name a Subject
Identifier-bearing claim from which a Subject Authority is
determinable.

An ID-JAG is presented with a `grant_type` value from {{ID-JAG}}
§4.4, and its JWT `typ` header is `oauth-id-jag+jwt` ({{ID-JAG}}
§4.4.1). This document
defines no binding for any other identity assertion, so {{rasp}}
step 2 rejects one unless another specification defines a binding
for its grant profile and the Trust Policy lists that profile.

## ID-JAG {#id-jag-profile}

For ID-JAG {{ID-JAG}}, `authorization_grant_profiles_supported`
contains `urn:ietf:params:oauth:grant-profile:id-jag`. The Subject
Identifier for ID-JAG is the top-level `email` claim, accompanied by
`email_verified=true`, extracted per
{{subject-authority-determination}}. {{ID-JAG}} §3.1 does not define
`email_verified`, so requiring it narrows {{ID-JAG}}: an Assertion
Issuer whose `email` a Resource Authorization Server uses has to send
it.
When the Trust Policy contains
a `subject_namespace_authorization` method, {{rasp}} step 3
requires the ID-JAG to carry that Subject Identifier and requires
rejection if it is absent or unresolvable.

Passing step 4 of {{rasp}} is how the Resource Authorization Server
decides that an ID-JAG's `iss` identifies an IdP Authorization Server
it trusts ({{ID-JAG}} §4.4.1). It does not decide the trust in `iss`
and `tenant` together that the same section requires of a
multi-tenant issuer for the recipient tenant, which `aud`,
`aud_tenant`, or the server's trust relationship with the issuer
identifies. That trust remains the Resource Authorization Server's
own configuration.

A namespace method can bind authorization to a tenant using the
`tenant` claim that {{ID-JAG}} §6.1 requires of a multi-tenant
issuer. {{DAI}} §Shared Issuer Variant: Multi-Tenant Identity
Provider gives an example. A match on `tenant` establishes that the
Subject Authority authorized that (`iss`, `tenant`) pair for its
namespace, not the recipient-tenant trust above.

The Resource Authorization Server uses the `email` claim only as
{{subject-use}} permits and for Subject Authority evaluation, and
step 2 of {{rasp}} checks its format against
`subject_identifier_formats_supported`. The Resource Authorization
Server MUST NOT treat the mere presence or value of the claim as
proof that the ID-JAG issuer is authoritative for the subject. Issuer
acceptability is established only by evaluating the Trust Methods.

# Security Considerations

Implementations SHOULD follow {{RFC9700}} for grant processing
and client authentication.

## Unverified Claim Exploitation {#unverified-claim}

Source selection ({{multiple-sources}}) runs before the identity
assertion's claims are validated against any Trust Method's
evidence, so it acts on an untrusted payload. A Trust Method whose
selection considers multiple claims, applies preference ordering, or
falls back from one input to another gives an attacker a selection
lever. The attacker constructs an identity assertion whose claims
satisfy several bindings, so that selection picks the weakest or
most attacker-favorable evidence source.

For example, an identity assertion carries
`sub: alice@victim.example` and
`tenant_context: attacker-tenant.example`, and a Trust Method selects
the evidence source by tenant context when present, falling back to
subject domain. The Resource Authorization Server validates the
identity assertion against the attacker-controlled Issuer
Authorization Policy of attacker-tenant.example and accepts a claim
about a victim.example subject.

Deterministic source selection ({{multiple-sources}}) removes the
lever. The `email` extraction registered by this document derives the
Subject Authority deterministically from a single claim and does
not fall back; specifications registering additional extractions
MUST preserve this property.


## Applicability Bypass {#applicability-bypass}

The combination rule ({{combination-rule}}) requires the Resource
Authorization Server to evaluate every applicable category. If a
Trust Method specification or local configuration lets
applicability depend on the incoming identity assertion, an attacker
can waive a category by constructing a matching identity assertion.
For example, if namespace authorization does not apply to an
assertion from a legacy issuer, or to one carrying a legacy-flag
claim, the attacker sends such an assertion, and the Resource
Authorization Server relies on issuer authentication alone.
{{category-applicability}} therefore makes applicability a property
of the published Trust Policy. Traffic that legitimately predates a
category's availability is handled at the policy layer, not by
waiving the category. Policy per deployment phase is a configuration
boundary, while a waiver driven by the identity assertion is a
boundary the attacker controls.


## Evidence Source Compromise {#authority-source-compromise}

The publication channel is the authority binding and the
highest-value target. An attacker who compromises it (DNS hijack,
TLS misissuance plus DNS redirect, registrar account takeover,
compromise of the federation operator's signing key) speaks as the
party whose evidence the Trust Method consults, and the evidence it
publishes is indistinguishable from legitimate evidence.

This framework provides no cryptographic recovery from
publication-channel compromise. Recovery is operational. Trust
Method specifications SHOULD recommend operational defenses
appropriate to their
publication channel (DNSSEC, registry-lock, CAA records,
Certificate Transparency monitoring, federation key rotation).
{{DAI}} §Security Considerations gives the DNS+HTTPS
publication-channel compromise model.

{{FEDERATION}} covers trust anchor key rollover.

## Scope of Namespace Authorization {#scope-of-namespace-authorization}

A Subject Authority directly lists the Assertion Issuers it
authorizes. A federation chain can authenticate a listed issuer
through intermediaries. It cannot extend the list to other members
of the federation.

Each authorization identifies an issuer. The source of the key
that speaks for that issuer is a separate trust decision
({{rasp}} step 2). A federation superior can supply the issuer's
key source under {{FEDERATION}}. Without federation, the party
that controls the issuer's metadata controls its key unless the
server configures the key locally. A policy host named by a
{{DAI}} `uri=` pointer can change the list itself unless the
Subject Authority pins the policy's signing key. Each of these
parties is trusted for every namespace that lists the issuer. The
combination rule does not defend against them: the first two act as
a listed issuer, and the third decides the list.

The grant profile's replay and client-binding checks still apply.
Resource Authorization Servers
MUST NOT infer any of the following from a successful trust-policy
evaluation:

- The named subject exists at the Assertion Issuer or controls
  the email local-part ({{DAI}} §Email Local-Part Is Not Authenticated).
- The subject's current employment, enrollment, or organizational
  status.
- The strength, freshness, or method of the Assertion Issuer's
  authentication.
- Account-linking semantics (case sensitivity, plus-address or
  alias handling) compatible with this Resource Authorization
  Server's.
- Suitability for any specific risk class, scope sensitivity, or
  compliance regime.

The server applies its own account-linking rules. An issuer
authorized for `attacker.example` can send a verified email address
in that domain alongside an `aud_sub` or `sub_id` that names an
account elsewhere. {{subject-use}} limits which claims the server
can use. Audience restrictions come from the grant profile and
the assertion's `aud` claim. A compromised authorized issuer can
target any consumer that trusts it.

Withdrawing an issuer's authority takes effect as cached evidence
expires ({{DAI}} §Caching). It does not revoke individual grants
or tokens already issued. See {{RFC7009}} and {{RFC7662}} for
token revocation and introspection.

## Policy Document Integrity {#integrity}

The Trust Policy MUST be served over HTTPS with TLS server
authentication, and its integrity rests on TLS. It carries no
signature. Mirrored or cached copies of a Trust Policy MUST NOT be
relied on beyond their HTTP cache lifetime ({{caching}}). A Resource
Authorization Server enforces its Trust Policy from its own
configuration, and a client uses the published copy only for
discovery ({{client-processing}}). A substituted Trust Policy can
therefore mislead a client's choice of Assertion Issuer but not
change what the Resource Authorization Server accepts.

An Issuer Authorization Policy decides acceptance. The Trust Method
specification that defines it supplies its integrity protection, such
as {{DAI}} §Signed Policy, and its cache and stale-use bounds
({{trust-method-spec-requirements}}).

## Downgrade Attacks {#downgrade}

Or-semantics apply within a category, and a client cannot observe
per-subject local requirements. A client can therefore choose a
weaker listed Trust Method. That choice is not a protocol violation
the client can be held to but a condition the Resource Authorization
Server rejects. A Resource Authorization Server that supports
multiple Trust Methods SHOULD define local precedence rules.
Resource Authorization Servers MUST enforce differentiated
requirements at token request time rather than relying on the policy
document alone. The combination rule in {{rasp}} prevents downgrade
across categories, such as satisfying only an
`issuer_authentication` method when a
`subject_namespace_authorization` method also applies.

## Trust Policy Caching {#caching}

Consumers cache the Trust Policy using HTTP caching ({{RFC9111}}),
bounded by a local maximum cache lifetime. Each Trust Method
specification bounds the caching of the evidence it retrieves
({{trust-method-spec-requirements}}), independently of the Trust
Policy's cache. Transport integrity is addressed in {{integrity}}.

## Observability

For troubleshooting, deployments can record the Trust Policy
version, issuer, methods evaluated, evidence sources, Subject
Identifier format, and decision, subject to the privacy
considerations below.

# Privacy Considerations

Trust policies are typically unauthenticated HTTPS resources. An
adversary can scrape them across many Resource Authorization Servers
to learn:

- which Trust Methods, and which evidence sources such as federation
  trust anchors, each one accepts; and
- which Subject Identifier formats each one honors.

This aids targeted attacks, such as prioritizing compromise of a
heavily relied-upon evidence source. Operators SHOULD publish only
what clients need to determine whether they can attempt issuance.

A Subject Authority lookup by a Resource Authorization Server reveals
the queried Subject Authority to the parties on the Trust Method's
publication channel, such as DNS resolvers and a policy host
({{DAI}} §Privacy Considerations). Resource Authorization Servers
should treat the relationship between a Subject Authority and an
Assertion Issuer as sensitive operational data and avoid sending
full Subject Identifiers in policy URLs, query parameters, logs, or
telemetry.

# Internationalization Considerations

The `email` format can carry an internationalized domain. Consumers
convert the domain to A-label form by UTS #46 nontransitional
processing before Public Suffix List matching, and compare A-labels
using case-insensitive ASCII comparison
({{subject-authority-determination}}).

Because comparison uses the A-label form, Unicode domains that map
to different A-labels are different Subject Authorities, however
similar they look. A-label comparison does not by itself defend
against homograph confusion shown to a human at account-linking or
display time, which is out of scope and left to the consuming
application. A Resource Authorization Server that links accounts by
email compares the full domain in this A-label form ({{subject-use}}),
so that a Unicode string that maps to a different Subject Authority
cannot land on another user's account.

The `email` extraction uses the simple single-`@` rule, not the full
{{RFC5321}} Mailbox grammar. Internationalized email addresses
(SMTPUTF8, {{RFC6530}}) whose local-part requires UTF-8 are outside
its scope. The domain of such an address is handled normally once
isolated. A future Subject Identifier format could define richer
address handling by registering its own extraction procedure
({{iana-authority-registry}}).

# IANA Considerations

## Trust Policy Registrations

### OAuth Authorization Server Metadata Registry

Registers `identity_assertion_trust_policy_uri` in the IANA "OAuth
Authorization Server Metadata" registry:

Metadata Name:
: `identity_assertion_trust_policy_uri`

Metadata Description:
: HTTPS URI identifying the Resource Authorization Server's Identity
Assertion Issuer Trust Policy document.

Change Controller:
: IETF

Specification Document:
: This document

### Identity Assertion Trust Method Categories Registry {#iana-trust-method-categories-registry}

IANA is requested to establish a new registry titled "Identity
Assertion Trust Method Categories" under the "OAuth Parameters"
registry group. This registry backs the category values used by the
Trust Methods registry.

Registration policy: Specification Required {{RFC8126}}.

Each registry entry contains a Category Name (character set `[a-z0-9_]`),
a Description of the trust question the category answers, a Change
Controller, and a Specification Document.

Designated Expert instructions: the expert verifies that the proposed
category answers a trust question distinct from existing categories,
so that the cross-category AND semantics of {{combination-rule}}
remain meaningful, and that the description makes clear what
evidence satisfies it. Categories that merely rename or subdivide an
existing category SHOULD be rejected.

Initial entries, each with Change Controller IETF and Specification
Document this document:

| Category Name | Description |
|-|-|
| `issuer_authentication` | Establishes that the Assertion Issuer is an authentic, recognized entity |
| `subject_namespace_authorization` | Establishes that the Assertion Issuer is authorized by the subject's namespace owner |

### Identity Assertion Trust Methods Registry {#iana-trust-methods-registry}

IANA is requested to establish a new registry titled "Identity
Assertion Trust Methods" under the "OAuth Parameters"
registry group.

Registration policy: Specification Required {{RFC8126}}.

Each registry entry contains:

Identifier:
: Short string used as the `method` value in a Trust Method object.
Identifiers MUST use the character set `[a-z0-9_]` and SHOULD
describe the trust evaluation procedure.

Category:
: One value registered in the Trust Method Categories registry
({{iana-trust-method-categories-registry}}).

Parameters:
: Additional JSON members defined for this Trust Method, with their
JSON types and whether each is REQUIRED or OPTIONAL.

Change Controller:
: The party responsible for change control.

Reference:
: A reference to the specification defining the Trust Method.

Designated Expert instructions: the expert verifies that:

- the identifier is unique and descriptive;
- the category is registered;
- the Trust Method's evidence and evaluation procedure are specified
  precisely enough for interoperable implementation (including its
  mapping onto the Affirmative/Negative/Indeterminate lookup states
  and any cache-lifetime bounds, per
  {{trust-method-spec-requirements}}); and
- parameter names do not collide in meaning with parameters of other
  methods in a way that would be ambiguous when methods are combined.

This document registers no initial entries. {{DAI}} and
{{FEDERATION}} register the first Trust Methods.

### Trust Policy Members Registry {#iana-trust-policy-members-registry}

IANA is requested to establish a new registry titled "Identity
Assertion Issuer Trust Policy Members" under the "OAuth Parameters"
registry group.

Registration policy: Specification Required {{RFC8126}}.

Each registry entry contains:

Member Name:
: JSON member name used in the Trust Policy document.

Member Description:
: A short description of the member's semantics.

Decision-Affecting:
: Whether the member is decision-affecting ({{terminology}}).

Change Controller:
: The party responsible for change control.

Specification Document:
: A reference to the specification defining the member.

Designated Expert instructions: the expert verifies that:

- the member name does not collide with an existing member;
- the member's semantics and JSON type are specified;
- the registration states whether the member is decision-affecting
  ({{terminology}}); and
- any decision-affecting member states how a consumer that does not
  recognize it behaves.

Unrecognized members are ignored by default. A member requiring
fail-closed handling needs the criticality mechanism of
{{critical-members}}.

Initial entries, each decision-affecting, with Change Controller IETF
and Specification Document this document:

| Member Name | Member Description |
|-|-|
| `resource_authorization_server` | Resource Authorization Server issuer identifier |
| `authorization_grant_profiles_supported` | Supported identity assertion grant profile identifiers |
| `subject_identifier_formats_supported` | Supported Subject Identifier formats |
| `issuer_trust_methods` | Trust Method requirements enforced for incoming identity assertions |
| `crit` | Names decision-affecting members that a consumer has to understand to process the document |

## Subject Authority Extraction Procedures Registry {#iana-authority-registry}

IANA is requested to establish a new registry titled "Subject
Authority Extraction Procedures" under the "OAuth Parameters"
registry group.

Registration policy: Specification Required {{RFC8126}}.

Each registry entry contains:

Subject Identifier Format:
: The Subject Identifier format identifier (typically registered in
the "Security Event Subject Identifier Formats" registry per
{{RFC9493}}).

Subject Authority Form:
: A short description of the form taken by the Subject Authority for
this format (for example, "DNS domain", "URL host").

Extraction Procedure:
: A reference to the specification text that defines how the Subject
Authority is computed from a Subject Identifier of this format.

Change Controller:
: The party responsible for change control.

Designated Expert instructions: the expert verifies that:

- the format has a well-defined namespace authority;
- the extraction procedure is deterministic (two consumers compute
  the same Subject Authority from the same Subject Identifier); and
- the procedure specifies exact-match comparison semantics per
  {{subject-authority-determination}}.

Specifications that define a Subject Identifier format with a
well-defined namespace authority are expected to register it here.

Initial entries:

| Subject Identifier Format | Subject Authority Form | Extraction Procedure | Change Controller |
|-|-|-|-|
| `email` | DNS domain | {{subject-authority-determination}} of this document | IETF |

--- back

# Agent Platform Walkthrough {#example-agent-platform}

This appendix is non-normative. It shows how a customer's Issuer
Authorization Policy, listing the agent platforms it authorizes,
keeps an unauthorized provider from impersonating users in the
customer's email namespace.

**Cast:** customer `example.com` (owns the email domain); agent
platform `https://agentprovider.example` (mints ID-JAGs after
federated SSO from the customer's primary Identity Provider); tool
provider `https://toolprovider.example` (the Resource Authorization
Server); end user `alice@example.com`. The agent platform gives each
customer its own issuer identifier, here
`https://agentprovider.example/example-com`. A platform using one
issuer identifier for every customer would send `tenant` in every
ID-JAG ({{id-jag-profile}}), and the customer would list it with
that `tenant` value in the DNS pointer form ({{DAI}}
§Single-Issuer Multi-Tenant Identity Providers).

**Publication.** The customer publishes:

~~~
_oauth-issuer-policy.example.com. IN TXT (
    "v=oauth-issuer-policy1;"
    "authority=example.com;"
    "issuer=https://agentprovider.example/example-com" )
~~~

The tool provider's Trust Policy lists `domain_authorized_issuer`.
After Alice signs in to the agent platform (out of scope here), the
agent platform mints an ID-JAG:

~~~ json
{
  "iss": "https://agentprovider.example/example-com",
  "aud": "https://toolprovider.example",
  "exp": 1780166400, "iat": 1780166100, "jti": "b9c1...",
  "sub": "user-3f81a2", "client_id": "f53f191f9311af35",
  "email": "alice@example.com", "email_verified": true
}
~~~

**Verification.** The tool provider:

- authenticates the client (`private_key_jwt`);
- validates the ID-JAG per {{ID-JAG}};
- extracts the Subject Authority `example.com` from the email claim;
- queries `_oauth-issuer-policy.example.com` and confirms that the
  `iss` value matches an authorized issuer; and
- issues a token.

**What this protects against.** Suppose `attacker.example` mints
its own assertion claiming `email: alice@example.com,
email_verified: true`, with a signature that validates against its
own JWKS and the correct audience. The tool provider extracts
Subject Authority `example.com`, looks up the customer's policy, and
finds that `https://attacker.example` is not an authorized issuer.
The Trust Method fails, and the tool provider
rejects with `invalid_grant`. The self-asserted `email_verified`
has no force: unless the customer lists `https://attacker.example`,
that issuer cannot impersonate users in `example.com`.

# Open Questions {#questions}

These questions are for discussion. The rules in the body apply
while the questions remain open.

| Topic | Question |
|-|-|
| Mixed deployments (#14) | Can bilateral configuration cover domains that publish no policy? How would a server distinguish absence from a suppressed denial? |
| Client recognition (#47) | What evidence could identify a DNS-named client or one whose registered `client_id` differs from its federation Entity Identifier? |
| Transient failures | Can a server signal that a client should retry without revealing a trust decision? |
| Outbound fetches | Is the recommended limit of 20 fetches practical when neither the client nor the issuer has a cached federation chain? |
| Domain boundaries | How can publishers and servers agree on a Public Suffix List snapshot when a domain changes status? |
| Terminology | Would a shorter name for the Identity Assertion Issuer Trust Policy make it clearer which party publishes it? |

The issue numbers refer to the
[shared issue tracker](https://github.com/mcguinness/draft-mcguinness-oauth-id-assertion-framework/issues).

# Document History

This appendix is non-normative and will be removed before publication.
A number in parentheses is a closed issue in the
[issue tracker](https://github.com/mcguinness/draft-mcguinness-oauth-id-assertion-framework/issues)
for this document, which holds the details of that change.

-01

  * Group token processing into five steps and collect the rules
    for using subject identifiers in {{subject-use}}.
  * Drop the provision for Trust Method specifications to define
    additional lookup states; the three states remain. Consolidate
    the namespace security considerations, move the shared-hosting
    guidance to {{DAI}}, and add Open Questions ({{questions}}).
  * Limit each Trust Policy to one subject namespace authorization
    method. This removes the need to resolve conflicts between
    methods in that category.
  * Discover the Trust Policy through authorization server metadata
    alone. Remove the Protected Resource Metadata parameter and the
    dedicated well-known URI for the Trust Policy.
  * Move the `openid_federation` Trust Method, including its OpenID
    Federation 1.1 alignment (#20), and client recognition (#32) to
    {{FEDERATION}} (#38). A policy written against an earlier
    editor's copy that uses `client_trust_methods` needs the member
    added to `crit` before a server that implements only this document
    consumes it.
  * Remove `signed_policy` and the `trust-policy+jwt` media type from
    the Trust Policy; signed-policy processing moves to {{DAI}} (#21).
  * Forbid waivers that a Subject Authority publishes, such as a
    monitoring mode, and define how methods in one category combine
    (#22).
  * Rely on {{ID-JAG}} §6.1, which requires a multi-tenant Assertion
    Issuer to send `tenant` in every ID-JAG (#26).
  * Return `invalid_grant` for a rejection in steps 1 through 4 of
    Resource Authorization Server processing, and recommend client
    authentication before Trust Method lookups (#28).
  * Add outbound-fetch requirements, UTS #46 processing for
    internationalized domains, and a key-binding security
    consideration (#27).
  * Expand the motivation, and add tables and explanations for
    readers (#29).
  * Limit subject resolution to the evaluated identifier, bound reuse
    of federation evidence to 24 hours, and evaluate client
    recognition before the assertion (#34).
  * State the trust decision once, in OAuth terms, as part of
    processing; open with one example exchange (#38).
  * Apply the framework to ID-JAG only, removing the generic
    JWT-bearer binding; keep one worked example; move the Future
    Extensions and FAQ appendices to the issue tracker; trim the
    Introduction and Security Considerations (#38).
  * Require that an assertion's verification key be bound to `iss`
    independently of the assertion (#38).
  * Limit subject resolution under every Trust Policy; link accounts
    by the full A-label email domain. Limit the no-fall-through rule
    to namespace methods. State that passing the Trust Policy is how a
    server trusts an ID-JAG's issuer (#46).
  * Under a policy with no namespace method, stop using or conveying
    an unevaluated `email` instead of rejecting the assertion; reject
    an email domain matched only by the Public Suffix List's default
    rule; allow one category per Trust Method (#46).
  * Editorial changes for readability.

-00

  * initial draft
