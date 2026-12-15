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

This document defines how an OAuth authorization server that
accepts the Identity Assertion JWT Authorization Grant (ID-JAG)
publishes and enforces the conditions under which it accepts the
issuer of an identity assertion. The authorization server publishes
a JSON Trust Policy, located through its authorization server
metadata, that lists the Trust Methods it requires in each of
several categories, such as authentication of the issuer and
authorization of the issuer by the owner of the subject's
namespace. At the token endpoint, the authorization server accepts
an identity assertion only if every listed category is satisfied,
and it fails closed when the required evidence cannot be obtained.
Companion specifications define Trust Methods based on OpenID
Federation and on issuer authorization published by the owner of a
DNS domain.

--- middle

# Introduction

The Identity Assertion JWT Authorization Grant (ID-JAG) {{ID-JAG}},
a profile of the JWT bearer authorization grant {{RFC7523}}, allows
a client to present an identity assertion issued by one
authorization server to another, the Resource Authorization Server.
{{I-D.ietf-oauth-identity-chaining}} describes the use of such
assertions across trust domains. Both leave to local policy whether
the Resource Authorization Server accepts the assertion's issuer
for the subject that the assertion names.

In current deployments, each customer of a Resource Authorization
Server typically proves control of its domain and configures its
identity provider separately at that server. The configuration is
repeated at every Resource Authorization Server the customer uses
and updated whenever the customer changes identity providers, and
it does not extend to issuers, such as agent platforms, that have no
prior relationship with the Resource Authorization Server. When an
identity provider serves many tenants, the
Resource Authorization Server also needs to know which tenant the
customer has authorized.

Authenticating the issuer does not establish that the issuer is
authorized for the subject's namespace: an issuer that is a
recognized member of a federation can sign an identity assertion
naming any email address. In the nOAuth account takeover
{{NOAUTH}}, an attacker set an email address on a user in the
attacker's own tenant, and an application linked accounts by that
address.

This document defines a Trust Policy in which a Resource
Authorization Server states the conditions under which it accepts
an Assertion Issuer, and the processing that enforces those
conditions at the token endpoint. The conditions are expressed as
Trust Methods in independent categories: issuer authentication
establishes that the issuer is a recognized participant, and
subject namespace authorization establishes that the owner of the
subject's namespace has authorized the issuer. The owner of a
domain can therefore state once which issuers and tenants may
assert identities in its domain, and every Resource Authorization
Server can check that statement. Namespace authorization
complements, and does not replace, the Resource Authorization
Server's own account-linking rules
({{scope-of-namespace-authorization}}).

## Overview {#overview}

In the following example, two identity providers are members of
the same federation, and each can sign an identity assertion about
the subject `alice@example.com`. The owner of `example.com` has
authorized only one of them. A Resource Authorization Server that
requires both categories evaluates two kinds of evidence:

- Issuer authentication: the Assertion Issuer identified by the
  `iss` claim is a member of a federation that the Resource
  Authorization Server accepts, and the assertion's signature
  verifies under a key that the federation binds to that issuer
  ({{FEDERATION}}).
- Namespace authorization: the owner of `example.com`, its Subject
  Authority, authorizes that issuer. Under {{DAI}}, the Subject
  Authority publishes an Issuer Authorization Policy in DNS,
  optionally referring to an HTTPS document.

The Resource Authorization Server publishes its own Trust Policy,
which states the checks it requires rather than listing acceptable
issuers, so it can accept issuers that it has not configured
individually. The following is an example of a Trust Policy that
requires both categories:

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

Both identity providers satisfy the federation check, but only the
one that `example.com` lists satisfies the namespace check. The
Resource Authorization Server rejects an identity assertion from the
other provider with the `invalid_grant` error code, even when the
assertion contains the `email_verified` claim with the value `true`.

## Documents in the Family and Scope {#family}

This document defines the trust model ({{delegation-model}}), the
Trust Policy format ({{trust-policy-document}}), and the processing
at the token endpoint ({{rasp}}). Two companion specifications
define the Trust Methods used in the example:

- {{DAI}} defines `domain_authorized_issuer` and the Issuer
  Authorization Policy that the owner of a domain publishes. The
  exchange in {{example-agent-platform}} uses this method alone.
- {{FEDERATION}} defines `openid_federation` for authenticating
  issuers and `openid_federation_client` for recognizing the client
  that presents the assertion.

This document binds the framework to ID-JAG ({{id-jag-profile}}).
It requires a verification key bound to the `iss` value, restricts
the claims used to identify the subject, and requires the
`email_verified` claim to be `true` when the Resource Authorization
Server uses the `email` claim. Another grant profile requires its
own binding and an entry in the Trust Policy (step 2 of {{rasp}}).

The `email` extraction procedure covers users; other Subject
Identifier formats can cover workloads and agents
({{iana-authority-registry}}). The framework does not establish
authority to attest to attributes such as employment or
professional qualifications. When an assertion carries such an
attestation, the issuer checks still apply to its namespace-bound
subject.

## Relationship to Existing Mechanisms

WebFinger {{RFC7033}} and OpenID Connect Discovery
{{OIDC-DISCOVERY}} help a client find an issuer before
authentication. This framework instead helps a Resource
Authorization Server evaluate the issuer of an identity assertion
that it has received.
Appendix A.1 of {{DAI}} compares the
domain check with other uses of DNS.

## Conventions

{::boilerplate bcp14-tagged}

# Terminology {#terminology}

This document uses OAuth 2.0 terminology {{RFC6749}}. The following
terms distinguish the parties, their policies, and the evidence that a
Resource Authorization Server evaluates.

Resource Authorization Server:
: The OAuth authorization server that receives an identity assertion as
  an authorization grant, evaluates its Trust Policy, and issues access
  tokens for a protected resource.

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
: The OAuth specification governing how a client presents the assertion
  as an authorization grant, such as {{ID-JAG}}.

Subject Identifier:
: A value that identifies the subject in a named format, such as
  `email` {{RFC9493}}. The grant profile binding ({{bindings}})
  designates the claim that carries it.

Namespace-bound Subject Identifier:
: A Subject Identifier whose format has a registered Subject
  Authority extraction procedure ({{iana-authority-registry}}).

Namespace method:
: A Trust Method in the `subject_namespace_authorization` category
  ({{trust-method-categories}}).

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
: A party that retrieves and processes either policy. This includes a
  client discovering the Resource Authorization Server's requirements
  and a Resource Authorization Server evaluating an assertion. Unless
  stated otherwise, requirements for consumers apply to both.

Decision-affecting member:
: A policy member that can affect acceptance of an assertion.
  Registered members are decision-affecting unless their registration
  says otherwise or they serve only to record publication time or
  carry a signature over other members.

# Trust Model {#delegation-model}

A Trust Method evaluates one condition about a party to the exchange.
The information that a Trust Method evaluates, such as a federation
trust chain or an Issuer Authorization Policy, is its "evidence".
The "evidence source" is the trust anchor, registry, publication
channel, or local configuration from which the Resource
Authorization Server accepts that evidence.

The Resource Authorization Server publishes or configures the
evidence sources it accepts; for example, it can trust a federation
trust anchor without knowing every member of the federation in
advance. The rules in this section apply both to Trust Method
specifications and to the decision in {{rasp}}.

## Trust Method Categories {#trust-method-categories}

Each registered Trust Method belongs to exactly one category
({{iana-trust-methods-registry}}). This document defines two
categories, both of which evaluate the Assertion Issuer:

`issuer_authentication`
: Establishes that the issuer identified by the `iss` claim is an
  authentic member of an ecosystem that the Resource Authorization
  Server recognizes.

`subject_namespace_authorization`
: Establishes that the Subject Authority has authorized the issuer
  to assert identities in the subject's namespace.

A Resource Authorization Server that accepts assertions about
namespace-bound subjects SHOULD list a
`subject_namespace_authorization` method in its Trust Policy. A Trust
Policy MUST NOT list more than one object in that category, even if
the objects name different methods; such a policy is malformed
(step 1 of {{rasp}}).

Other specifications MAY register additional categories
({{iana-trust-method-categories-registry}}). For example,
{{FEDERATION}} registers `client_recognition`, which evaluates the
client that presents the assertion.

## Cross-Category Combination Rule {#combination-rule}

In step 4 of {{rasp}}, the Resource Authorization Server requires every
category in the policy to be satisfied (AND across categories), and
a category is satisfied when at least one method listed in it
succeeds (OR within a category). When the policy lists a namespace
method, that method alone determines whether its category is
satisfied, because it is the only method in that category.

The Resource Authorization Server MUST NOT treat a satisfied category
as satisfying another.
Federation membership alone does not establish authority over a
domain, and listing an issuer in a domain's Issuer Authorization
Policy does not by itself authenticate the issuer or establish its
membership in a federation.

### Category Applicability {#category-applicability}

Category applicability is a property of the Trust Policy, not of
the assertion: only the categories and Trust Methods that the policy
lists apply, and the Resource Authorization Server selects the
policy independently of the assertion (step 1 of {{rasp}}). The
Resource Authorization Server MUST NOT omit a category in that policy
from evaluation because of anything the assertion contains or omits.
For
example, an assertion that omits the Subject Identifier when the
policy requires namespace authorization is rejected in step 3
of {{rasp}}.

Trust Method specifications MUST NOT make a category's
applicability depend on properties of the assertion. Rules based
on those properties can impose additional restrictions
({{subject-use}}).

A Trust Method specification MUST NOT define a published state
that lets an unauthorized issuer satisfy the category. For
example, a Subject Authority cannot waive the Resource Authorization
Server's requirement by publishing a monitoring mode.

## Multiple Evidence Sources Within a Category {#multiple-sources}

A Resource Authorization Server MAY accept evidence from multiple
evidence sources in one category; the category determines how a
Trust Method can choose among them.

For `subject_namespace_authorization`, the Trust Method
specification MUST define a deterministic selection rule
({{unverified-claim}}).

- The rule names its inputs, which can be a claim, a header, a
  request parameter, or a fixed tuple of values.
- The same inputs always select exactly one evidence source or
  produce the same failure. The presence, absence, or value of
  any other input cannot affect the result.
- The rule admits no preference order or fallback among candidates.

Within a namespace method, if evaluation of the selected source
fails or is Indeterminate, the Resource Authorization Server
MUST NOT try a different source ({{exception-handling}}).

For `issuer_authentication`, the policy trusts every listed source
equally. A Trust Method specification MAY accept evidence from any
of them. For example, `openid_federation` accepts a chain to any
listed trust anchor (Section 3.2 of {{FEDERATION}}).

## Lookup States and Fail-Closed {#exception-handling}

A lookup establishes what evidence is available; the Trust Method
then decides what that evidence establishes about the party it
evaluates. For example, a Resource Authorization Server can retrieve
a valid policy that denies the issuer authority over a domain.

### Lookup States

A Trust Method specification MUST map every lookup outcome to
exactly one of the following states and enumerate the signals on
its publication channel that produce each state.

Affirmative:
: The authoritative publication channel supplied well-formed
  evidence whose signature, if applicable, verifies and whose validity
  bounds hold at evaluation time. The Resource Authorization Server
  then evaluates the evidence, including any validity bounds on
  individual entries.

Negative:
: The publication channel authoritatively reports that evidence is
  absent. For a Trust Method with multiple publication channels for
  the same evidence source, the result is Negative only if every
  channel that the lookup procedure consults authoritatively reports
  that no evidence is published.

Indeterminate:
: The lookup established neither of the above, for example because
  the evidence could not be retrieved or could not be validated as a
  whole, including its signature and validity bounds. An
  Indeterminate result carries no information about the intent of
  the publishing party.

A Trust Method specification MAY define an explicit denial. For a
`subject_namespace_authorization` method, a published denial MUST
map to an Affirmative retrieval of evidence that does not authorize
the issuer. Other methods specify whether a denial maps to Negative
or to an Affirmative retrieval that denies authorization.

### Fail-Closed Requirements {#fail-closed-requirements}

Before deciding whether to accept the assertion, the Resource
Authorization Server MUST assign each lookup exactly one state, and
it MUST fail closed on Negative and Indeterminate results: neither
satisfies the Trust Method, and the combination rule
({{combination-rule}}) determines the effect on the category.

Trust Method specifications MUST NOT allow a Resource Authorization
Server to treat an Indeterminate result as Affirmative. During a
transient Indeterminate result on the live publication channel, the
Resource Authorization Server MAY rely on previously cached
Affirmative evidence within the Trust Method's stale-serving bound,
but it MUST NOT let repeated Indeterminate results extend the cache
lifetime beyond the Trust Method's stated maximum. Once that evidence
expires, a live lookup that remains Indeterminate cannot satisfy the
Trust Method.

# Trust Policy

## Metadata Publication {#metadata-publication}

The Resource Authorization Server advertises the location of its
Trust Policy in its authorization server metadata {{RFC8414}}.

`identity_assertion_trust_policy_uri`
: OPTIONAL. HTTPS URI of the Trust Policy document.

A Resource Authorization Server that applies different Trust
Policies to different clients publishes the policy that applies to
clients with which it has no prior relationship. Section 5.3 of
{{FEDERATION}} defines how a policy is selected based on client
authentication;
how a registered client learns its own policy is out of scope for
this document.

The following is an example of the relevant authorization server
metadata:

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
- They MUST reject a policy that contains duplicate member names at
  any level.
- They MUST ignore unrecognized members unless the `crit` member names them
  ({{critical-members}}).

{{iana-trust-policy-members-registry}} lists the registered members.

### Members

`resource_authorization_server`
: REQUIRED. The Resource Authorization Server's issuer identifier. It
  MUST exactly match the `issuer` value in the Resource Authorization
  Server's metadata {{RFC8414}}.

`authorization_grant_profiles_supported`
: REQUIRED. A JSON array of grant profile identifiers as defined in
  Section 7.2 of {{ID-JAG}}. If the Resource Authorization Server's
  metadata includes the parameter of the same name, every identifier in
  the policy MUST also appear in that parameter.

`subject_identifier_formats_supported`
: OPTIONAL. A JSON array of accepted Subject Identifier format
  names from {{RFC9493}} or other specifications. The list applies
  to all Trust Methods. A method MAY further restrict the formats
  it evaluates.

`issuer_trust_methods`
: REQUIRED. A non-empty JSON array of Trust Method objects
  ({{trust-methods}}). Only methods listed here count toward the
  combination rule for the issuer ({{combination-rule}}).
  Only `issuer_authentication` and
  `subject_namespace_authorization` methods belong in this array.
  A method from any other category is malformed here. Local policy
  can impose additional requirements ({{downgrade}}).

`crit`
: OPTIONAL. A non-empty JSON array naming members that a consumer
  needs to understand to process the policy ({{critical-members}}).

## Critical Members {#critical-members}

The `crit` member names members that a consumer needs to process to
interpret the policy correctly. No member is critical by default. For
example, Section 5.2 of {{FEDERATION}} requires a policy that includes
`client_trust_methods` to name it in `crit`.

When present, `crit` MUST be a non-empty array of strings. Each
string SHOULD name a member present in the object that contains
`crit`. Names do not refer to members of nested objects.

A consumer applies three checks.

- It MUST reject the document if `crit` is present but is not a
  non-empty array of strings.
- It MUST reject the document if `crit` names itself.
- For each name in `crit`, the consumer MUST reject the document
  as malformed if it does not recognize the named member or has
  not implemented its processing rules.

A Trust Method specification MAY adopt these rules for its own policy
documents, as {{DAI}} does. JSON Web Signature uses a similar mechanism
for critical header parameters ({{Section 4.1.11 of RFC7515}}).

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
- A Resource Authorization Server evaluating an identity assertion
  MUST reject the assertion if any object is unrecognized or
  malformed (step 1 of {{rasp}}).

### Requirements on Trust Method Specifications {#trust-method-spec-requirements}

A Trust Method specification MUST define the following:

- Registration: the method identifier, its category, and its
  parameters, with each parameter's JSON type and whether it is
  REQUIRED or OPTIONAL.
- Evaluation: the evidence, and a precise procedure for deciding
  whether the issuer satisfies the method for the subject or, if the
  category evaluates another party, whether that party does.
- Source selection: for a namespace method, the deterministic
  mapping from Subject Identifier to Subject Authority
  ({{multiple-sources}}).
- Lookup outcomes: the mapping of retrieval and evaluation results
  to the states in {{exception-handling}}, and which conditions fail
  closed.
- Caching: bounds on evidence lifetimes, including any stale use
  during an Indeterminate lookup, or a statement that the method
  caches nothing.
- Signed evidence: how the signer and verification key are bound to
  the party whose authority the evidence represents, through a
  channel independent of the signed evidence and such that a party
  that controls the evidence or its delivery channel cannot
  substitute either the signer or the key.

Evidence about an Assertion Issuer MUST identify the party whose
authority it represents, the Assertion Issuer, the claim type or
scope covered, and any applicable validity bounds.

### Subject Namespace Authorization Methods {#subject-namespace-authorization-methods}

These Trust Methods use evidence published by the Subject Authority
itself, typically under its domain through DNS or HTTPS. The Subject
Authority lists each issuer directly, and an authorized issuer
cannot delegate that authority to another issuer
({{scope-of-namespace-authorization}}). {{DAI}} defines one such
method.

## Subject Authority Determination {#subject-authority-determination}

The Resource Authorization Server determines the Subject Authority
whenever it uses a namespace-bound Subject Identifier, including use
under the local-policy exception in {{subject-use}}:

1. Identify the claim and its format from the grant profile binding
   ({{bindings}}). An assertion uses a format when the designated
   claim is present.
2. Apply the extraction procedure for that format
   ({{iana-authority-registry}}). If the claim maps to no registered
   format, the Resource Authorization Server cannot determine a Subject
   Authority.

If the policy requires namespace authorization, a failure to
determine the Subject Authority causes the assertion to be rejected
(step 3 of {{rasp}}); under the local-policy exception, the Resource
Authorization Server instead discards the identifier and continues
evaluating the assertion.

Consumers MUST match the resulting Subject Authority exactly;
wildcard, suffix, regular expression, and substring matches are not
permitted unless the format's extraction procedure explicitly allows
them.

### Email Extraction {#email-extraction}

For the address `alice@sales.example.com`, the Resource
Authorization Server consults the policy of `example.com` and
retains `sales.example.com` for account linking. Consumers obtain
both values from the top-level `email` claim as follows:

1. Check verification. The assertion MUST include the top-level
   `email_verified` claim with the JSON boolean value `true`. If
   the claim is missing or has any other value, consumers MUST
   treat the email identifier as invalid for Subject Authority
   determination. They MUST reject the assertion when evaluating
   `email` for a required namespace check. Consumers MUST NOT treat
   an unverified address as an absent Subject Identifier.

2. Isolate the domain. Consumers MUST reject an `email` value
   unless it contains exactly one `@` and a nonempty domain after
   it. Remove a trailing dot from the domain. The local part plays
   no role in extraction. This procedure supports a single unquoted
   `@` and excludes quoted local parts and other mailbox forms
   that require the full grammar in {{RFC5321}}.

3. Convert the full domain to A-label form. Apply `ToASCII`
   from {{UTS46}} with the following settings ({{RFC5891}}).

   - `Transitional_Processing=false`
   - `IgnoreInvalidPunycode=false`
   - `UseSTD3ASCIIRules=true`
   - `CheckHyphens=true`
   - `CheckBidi=true`
   - `CheckJoiners=true`
   - `VerifyDnsLength=true`

   Consumers MUST reject a domain if `ToASCII` reports an error.
   Different mappings can select different authorities; for
   example, transitional processing maps U+00DF (sharp s) to `ss`.

4. Find the registrable domain. Apply the Public Suffix List
   (PSL) matching algorithm {{PSL}} to the A-label domain, including
   wildcard (`*`) and exception (`!`) rules. Consumers MUST use
   both the ICANN and PRIVATE divisions. Omitting PRIVATE can
   direct the lookup to a hosting provider instead of its tenant.

   Consumers MUST reject an address whose domain is itself a public
   suffix. They MUST also reject an address if no explicit rule
   matches its domain and only the implicit default `*` applies.

   The Subject Authority is the public suffix together with the
   label immediately to its left. Compare A-labels using
   case-insensitive ASCII comparison.

### Public Suffix List Versioning {#psl-versioning}

A change to the PSL can change whose policy a Resource Authorization
Server consults, so two Resource Authorization Servers using
different snapshots can query different domains for the same address
and reach different trust decisions. The source selection rule in
{{multiple-sources}} is deterministic for a given Subject Authority.

Consumers SHOULD use a PSL snapshot no older than 30 days. Parties
that need identical results across verifiers SHOULD agree on or
pin a snapshot. Subject Authorities SHOULD monitor changes to the
list that affect their namespaces.

DMARC uses a DNS tree walk instead ({{Section 4.10 of RFC9989}});
whether a tree walk suits this framework is an open question.

### Subdomain Authority {#subdomain-authority}

Control of `sales.example.com` alone does not let a party override
the policy at `example.com`. A future procedure that assigns
authority to a subdomain would need explicit delegation from the
registrable domain's authority.

# Trust Policy Processing

A client uses the published Trust Policy to choose an Assertion
Issuer, while the Resource Authorization Server enforces the policy
from its own configuration. Local policy governs access, scopes,
roles, attributes, and account linking, subject to {{subject-use}}.

## Client Processing {#client-processing}

To obtain an identity assertion for a Resource Authorization Server,
the client takes the following steps.

1. Discover the Resource Authorization Server's metadata
   {{RFC8414}}.
2. Confirm that the `authorization_grant_profiles_supported` metadata
   parameter lists the desired grant profile (Section 7.2 of
   {{ID-JAG}}).
3. Retrieve the Trust Policy at `identity_assertion_trust_policy_uri`
   ({{metadata-publication}}).
4. Determine whether an available Assertion Issuer can satisfy
   the combination rule ({{combination-rule}}).
5. Check that the issuer can supply any Subject Identifier required
   by the grant profile in a format the policy lists, if the policy
   includes `subject_identifier_formats_supported`.
6. Request the identity assertion JWT from the selected issuer.

The client MUST NOT treat the policy as a guarantee that the
Resource Authorization Server will accept a particular assertion.

## Resource Authorization Server Processing {#rasp}

The Resource Authorization Server SHOULD complete any client
authentication that the grant profile requires before step 2, which
limits the lookups that an unauthenticated request can cause. Every
fetch in this procedure follows {{outbound-fetches}}.

A specification that registers a category states when its checks
run, which errors take precedence, and how its Trust Methods select
evidence sources ({{multiple-sources}}). For example, {{FEDERATION}}
requires client authentication and recognition before step 2 when
the selected policy lists client methods.

When an identity assertion JWT is presented at the token endpoint,
the Resource Authorization Server MUST perform the following steps:

1. Policy selection and validation. The Resource Authorization
   Server selects the Trust Policy that applies to the token request
   and parses it. The selection does not depend on any claim in the
   assertion ({{category-applicability}}). An extension can define
   selection based on authenticated properties of the request;
   otherwise, the Resource Authorization Server uses the policy that
   applies independently of those properties, such as the published
   policy ({{metadata-publication}}).

   If the policy is malformed, the Resource Authorization Server
   rejects the assertion. It groups all Trust Method objects by
   category, including objects in policy members other than
   `issuer_trust_methods`; a method listed in the wrong member is
   malformed. The Resource Authorization Server MUST reject the
   assertion if it does not recognize an object, if the object is
   malformed, or if it cannot assign the object to a known category.

2. Assertion validation. The Resource Authorization Server validates
   the assertion as the grant profile specifies ({{RFC7521}},
   {{RFC7523}}, {{ID-JAG}}). The verification key MUST be bound to
   the `iss` value independently of the assertion, through one of
   the following sources:

   - the `jwks_uri` in the issuer's metadata, located as specified
     in Section 7.1 of {{ID-JAG}}, including its fallback to OpenID
     Connect Discovery;
   - local configuration for that issuer; or
   - a key source authenticated by a Trust Method satisfied in
     step 4.

   A key or key location in a JOSE header parameter, such as `jwk`,
   `jku`, or `x5u`, is used only if one of these sources
   authenticates it. This strengthens Section 4.4.1 of {{ID-JAG}},
   which recommends `jwks_uri`.

   A Trust Method MAY restrict the source of the verification key.
   The Resource Authorization Server MUST NOT count such a method as
   satisfied unless the signature verifies under a key that the
   method permits, so verification can complete in step 4, once that
   key is resolved. For example, `openid_federation` requires a
   federation-bound key even when a key from the issuer's ordinary
   metadata verifies the signature (Section 4 of {{FEDERATION}}).

   The Resource Authorization Server also verifies that the grant
   profile has a binding ({{bindings}}) and is listed in the policy's
   `authorization_grant_profiles_supported` member. If the assertion
   uses a Subject Identifier format and the policy includes
   `subject_identifier_formats_supported`, it verifies that the
   format is listed there, unless the grant profile defines a
   different selection rule.

3. Subject Authority determination, when required. If the policy
   lists a `subject_namespace_authorization` method, the assertion
   MUST carry a Subject Identifier from which the Resource
   Authorization Server can determine a Subject Authority using
   {{subject-authority-determination}} or an equivalent registry.
   The Resource Authorization Server MUST reject the assertion if
   the identifier is absent or no Subject Authority can be
   determined, and it MUST NOT waive the category because the
   assertion omits the identifier.

   If the policy lists no namespace method, {{subject-use}} governs
   any use or disclosure of a namespace-bound Subject Identifier.

4. Trust Method evaluation. For each category in the policy, the
   Resource Authorization Server MUST reject the assertion unless the
   party that the category evaluates satisfies at least one method
   listed in that category ({{combination-rule}}). For both
   categories that this document defines, that party is the
   Assertion Issuer identified by the `iss` claim. Local policy MAY
   require additional Trust Methods for particular clients, subjects,
   or scopes.

5. Subject resolution and access decision. The Resource
   Authorization Server applies {{subject-use}}, its local rules for
   account linking, consent, authorization, and risk, and the grant
   profile's sender-constraining requirements.

If the assertion is rejected in any of steps 1 through 4, the
Resource Authorization Server MUST respond with the `invalid_grant`
error code (Section 5.2 of {{RFC6749}}), unless the grant profile,
the specification of a listed category, or the failed Trust Method
defines another error. This applies to a malformed policy in step 1
and to an unlisted grant profile in step 2. The Resource
Authorization Server MUST NOT include details of the trust
evaluation in an error response to a public client.

### Use of Subject Identifiers {#subject-use}

For subject resolution, account linking, and authorization, the
Resource Authorization Server MUST identify the subject using only
the following identifiers, subject to the exceptions below:

- Issuer-scoped identifiers: the `iss` and `sub` claims together,
  with the `tenant` claim when present (Section 6.3 of {{ID-JAG}}).
- The evaluated Subject Identifier: only the Subject Identifier that
  the namespace method evaluated in step 4.

Whenever the Resource Authorization Server links an account by email
address, it MUST use the address with its full domain in the A-label
form computed in {{email-extraction}}; substituting the registrable
domain or another Unicode mapping can link the wrong account.

If the policy requires namespace authorization and the Resource
Authorization Server cannot evaluate it, the Resource Authorization
Server MUST NOT use any subject or identity claim from the assertion
for account linking, authorization, or subject resolution.

When the policy lists no namespace method, the Resource Authorization
Server MUST NOT use a namespace-bound Subject Identifier for subject
resolution, account linking, or authorization, or convey it as an
attribute of the subject (for example, in an issued token or at
consent), unless local policy independently establishes the
issuer's authority over the namespace and the Subject Authority can
be determined from the identifier ({{subject-authority-determination}}).
Federation membership alone does not establish that authority. The
rest of the assertion is evaluated as usual.

The Resource Authorization Server can use another subject claim,
such as `aud_sub` or `sub_id` (Section 3.1 of {{ID-JAG}}), only if
local configuration trusts the Assertion Issuer for that claim. This
exception does not permit use of a namespace-bound Subject
Identifier that no namespace method evaluated.

The following non-normative table assumes that the assertion passes
the other checks, including any format check in step 2.

| Namespace method in the policy | Condition | Result | Usable identifiers |
|-|-|-|-|
| Yes | Subject Identifier absent or Subject Authority not determined | Rejected in step 3 | None |
| Yes | Subject Authority determined but the method fails | Rejected in step 4 | None |
| Yes | Method succeeds | Continues to step 5 | Issuer-scoped identifiers and the evaluated Subject Identifier |
| No | No namespace-bound Subject Identifier | Continues to step 5 | Issuer-scoped identifiers |
| No | Local policy establishes authority and the Subject Authority is determined | Continues to step 5 | Issuer-scoped identifiers and the full Subject Identifier |
| No | Local policy does not establish authority, or the Subject Authority is not determined | Continues to step 5 | Issuer-scoped identifiers only; the namespace-bound Subject Identifier is not conveyed |

The rule for other subject claims applies to every row that
continues to step 5. For example, an ID-JAG with an unverified email
address fails step 3 if the policy requires namespace authorization;
with no namespace method, the Resource Authorization Server discards
the address and can still resolve the subject using issuer-scoped
identifiers.

## Outbound Fetches {#outbound-fetches}

An assertion or a piece of evidence can direct the Resource
Authorization Server to a location that an attacker controls. The
following rules cover issuer metadata, key sets, and all evidence a
method retrieves, including policy documents. Each redirect hop counts
as a separate fetch.

- The Resource Authorization Server MUST NOT connect to private,
  loopback, link-local, unique-local, or other non-globally routable
  addresses unless local configuration explicitly permits the
  address range.
- It MUST connect to the address it checked. Resolving the
  name again could direct the connection to a different address.
- It MUST set a timeout for each fetch and MUST limit
  response sizes.
- It MUST bound the number of fetches per token request.
  A limit of at most 20 is RECOMMENDED. A lookup that would exceed
  the limit is Indeterminate.

Trust Method specifications MAY impose additional requirements.
For example, Section 4.4 of {{DAI}} prohibits redirects for policy
fetches.

# Grant Profile Bindings {#bindings}

A binding identifies the grant profile, the claim carrying the Subject
Identifier, and any other profile-specific JWT claims used to evaluate
Trust Methods. If a namespace method can apply, the binding MUST name a
claim from which the Resource Authorization Server can determine the
Subject Authority.

This document defines only the ID-JAG binding. For another profile,
step 2 of {{rasp}} requires both a binding defined by another
specification and a policy that lists the profile.

## ID-JAG {#id-jag-profile}

For an ID-JAG, the Resource Authorization Server uses the following values:

- The profile identifier in `authorization_grant_profiles_supported`
  is `urn:ietf:params:oauth:grant-profile:id-jag`.
- The token request uses a `grant_type` from Section 4.4 of {{ID-JAG}}.
  The JWT `typ` header parameter is `oauth-id-jag+jwt`
  (Section 4.4.1 of {{ID-JAG}}).
- The Subject Identifier is the top-level `email` claim. Step 2 of
  {{rasp}} checks the format. If the policy lists a namespace
  method, step 3 rejects a missing or unresolvable identifier.

Section 3.1 of {{ID-JAG}} does not define the `email_verified` claim.
This binding requires the issuer to include that claim with the
boolean value `true` whenever
the Resource Authorization Server uses the `email` claim
({{email-extraction}}). The Resource Authorization Server uses the
address only to determine the Subject Authority and as permitted by
{{subject-use}}. It MUST NOT treat the presence or value of the
`email` claim as proof of the issuer's authority.

Step 4 of {{rasp}} establishes trust in the issuer identified by the
`iss` claim for Section 4.4.1 of {{ID-JAG}}. For a multi-tenant
issuer, two
decisions remain distinct.

- Namespace authorization: Section 6.1 of {{ID-JAG}} requires the
  issuer to include the `tenant` claim, and a namespace method can
  check whether the Subject Authority authorized this particular
  (`iss`, `tenant`) pair (Appendix C.6 of {{DAI}}).
- Recipient tenant trust: the Resource Authorization Server uses its
  own configuration to decide whether it trusts that pair for the
  recipient tenant, as required by Section 4.4.1 of {{ID-JAG}}. The
  `aud` claim, the `aud_tenant` claim when present, or the Resource
  Authorization Server's trust relationship with the issuer
  identifies the recipient tenant. A successful namespace check does
  not make this decision.

# Security Considerations

Implementations SHOULD follow {{RFC9700}} for grant processing
and client authentication.

## Unverified Claim Exploitation {#unverified-claim}

Before checking an issuer's authority, a Resource Authorization
Server chooses whose evidence to consult, and even a correctly
signed assertion can contain claims that the issuer has no authority
to make. For example, an assertion can contain the `email` claim
`alice@example.com` and a `tenant_context` claim `attacker.example`.
A Trust Method that prefers `tenant_context` when present lets the
issuer direct the Resource Authorization Server to a policy that the
issuer controls, for an address in someone else's domain.

The `email` extraction derives the Subject Authority
deterministically from a single claim, `email`, and does not fall
back. Specifications registering additional extractions MUST
preserve this property ({{multiple-sources}}).

## Applicability Bypass {#applicability-bypass}

A Resource Authorization Server that skips namespace authorization
for assertions carrying a legacy flag allows any issuer to bypass
the check by setting the flag. During a migration, the Resource
Authorization Server selects the policy independently of the
assertion ({{category-applicability}}), and the same applies to
exceptions for particular issuers.

## Evidence Source Compromise {#authority-source-compromise}

An attacker who takes over a domain registration, redirects DNS
and obtains a fraudulent TLS certificate, or steals a federation
operator's signing key may be able to publish evidence that
verifiers accept as authentic. The framework provides no
cryptographic recovery from such a compromise.

Trust Method specifications SHOULD recommend operational defenses
appropriate to their publication channels. Examples include DNSSEC,
registrar locks, certificate monitoring, and key rotation. See
Section 9 of {{DAI}} for DNS and HTTPS and
Section 7.1 of {{FEDERATION}} for trust anchor key rollover.

## Scope of Namespace Authorization {#scope-of-namespace-authorization}

A Subject Authority lists issuers directly. Membership in a
federation does not extend that list to other members.

The Resource Authorization Server separately establishes which key
represents a listed issuer (step 2 of {{rasp}}), and the combination
rule does not protect against compromise of the parties that control
the key or the list:

- A federation superior can supply the issuer's key source
  (Section 7.2 of {{FEDERATION}}).
- Without federation, whoever controls the issuer's metadata
  controls its key, unless the Resource Authorization Server
  configures the key locally.
- A policy host named by a {{DAI}} `uri=` pointer can change the
  list, unless the Subject Authority pins the policy's signing key.

The Resource Authorization Server trusts each of these parties for
every namespace that lists the issuer.

The grant profile's replay and client-binding checks still apply.
Resource Authorization Servers MUST NOT infer any of the following
from a successful Trust Policy evaluation:

- The subject exists at the issuer or controls the email local part
  (Section 9.8 of {{DAI}}).
- The subject has any particular employment, enrollment, or
  organizational status.
- The issuer used a particular authentication method or achieved
  a particular strength or freshness of authentication.
- The issuer and the Resource Authorization Server apply compatible
  rules for case, aliases, or plus addressing when linking accounts.
- The assertion is suitable for a particular risk class, scope,
  or compliance regime.

An issuer authorized for one domain can include a verified address
in that domain alongside an `aud_sub` or `sub_id` claim naming an
unrelated account; the limits in {{subject-use}} apply to such
claims. A compromised authorized issuer can target any Resource
Authorization Server that trusts it, and the grant profile and the
`aud` claim restrict the audience of each assertion.

Cached evidence can delay the effect of withdrawing an issuer's
authority (Section 7 of {{DAI}}), and withdrawal does not revoke
identity assertions or tokens already issued. See {{RFC7009}} and
{{RFC7662}} for token revocation and introspection.

## Policy Document Integrity {#integrity}

The Resource Authorization Server MUST serve its unsigned Trust
Policy over HTTPS with TLS server authentication. A substituted copy
can mislead a client that is choosing an issuer, but because the
Resource Authorization Server enforces its own configuration,
changing the published copy alone does not change which assertions
it accepts.

An Issuer Authorization Policy, by contrast, directly affects that
decision. Its Trust Method defines its integrity protection and the
limits on caching and stale use
({{trust-method-spec-requirements}}); see, for example, Section 3.1 of {{DAI}}.

## Downgrade Attacks {#downgrade}

When a policy offers several methods in one category, a client can
choose an issuer that satisfies only the weakest of them, and it
might have no way to discover stricter local rules for a particular
subject. A Resource Authorization Server that supports multiple
Trust Methods SHOULD define local precedence rules. Resource
Authorization Servers MUST enforce requirements specific to a
client, subject, or scope when processing the token request, in
addition to requiring that every listed category is satisfied
({{combination-rule}}).

## Trust Policy Caching {#caching}

Consumers cache the Trust Policy using HTTP caching {{RFC9111}},
subject to a local maximum lifetime, and MUST NOT rely on a mirrored
or cached Trust Policy past its HTTP cache lifetime. Each Trust
Method sets separate limits for the evidence it retrieves
({{trust-method-spec-requirements}}).

## Observability

To diagnose a decision, operators can record the policy version,
issuer, methods evaluated, evidence sources, Subject Identifier
format, and outcome. The privacy considerations below also apply
to these records.

# Privacy Considerations

Public Trust Policies can reveal which Resource Authorization Servers
rely on the same
trust anchors, which checks they require, and which Subject
Identifier formats they accept. An attacker can use this information
to identify widely trusted targets. Operators SHOULD publish only
what clients need to decide whether to request an assertion.

Looking up a domain's policy reveals the domain to DNS resolvers
and policy hosts (Section 10 of {{DAI}}). Resource
Authorization Servers should treat the relationship between a
Subject Authority and an Assertion Issuer as sensitive and avoid
including full Subject Identifiers in URLs, query parameters, logs,
or telemetry.

# Internationalization Considerations

For an internationalized email domain, {{email-extraction}} applies
nontransitional UTS #46 processing before Public Suffix List
matching, and consumers compare A-labels using case-insensitive
ASCII comparison. The Resource Authorization Server retains the full
A-label domain for account linking ({{subject-use}}).

Two domains that look alike can have different A-labels, so A-label
comparison alone does not prevent visual confusion; applications
that display addresses or ask users to link accounts need to
consider it separately.

The `email` procedure supports internationalized domains, but
addresses whose local parts require UTF-8 (SMTPUTF8, {{RFC6530}})
are outside its scope; once isolated, the domain of such an address
undergoes the same processing. Other address formats can register
their own procedures ({{iana-authority-registry}}).

# IANA Considerations

This document requests one registration in the OAuth Authorization
Server Metadata registry and four new registries in the OAuth
Parameters registry group. All four new registries use the
Specification Required policy ({{Section 4.6 of RFC8126}}).
The following sections give the registration fields, review
criteria, and initial entries.

## OAuth Authorization Server Metadata Registry

IANA is requested to register the following parameter under
{{RFC8414}}.

Metadata Name:
: `identity_assertion_trust_policy_uri`

Metadata Description:
: HTTPS URI of the Resource Authorization Server's Identity
  Assertion Issuer Trust Policy.

Change Controller:
: IETF

Specification Document:
: {{metadata-publication}} of this document

## Identity Assertion Trust Method Categories Registry {#iana-trust-method-categories-registry}

IANA is requested to create the "Identity Assertion Trust Method
Categories" registry. Each entry contains a Category Name using
characters from `[a-z0-9_]`, a Description of the trust question,
a Change Controller, and a Specification Document.

The designated expert checks that the category asks a distinct
trust question and that the description identifies the evidence
that answers it. Categories that merely rename or subdivide an
existing category SHOULD be rejected ({{combination-rule}}).

For both initial entries, the Change Controller is the IETF and
the Specification Document is {{trust-method-categories}} of this
document.

| Category Name | Description |
|-|-|
| `issuer_authentication` | Establishes that the Assertion Issuer is an authentic member of a recognized ecosystem |
| `subject_namespace_authorization` | Establishes that the namespace owner authorizes the Assertion Issuer to assert identities in that namespace |

## Identity Assertion Trust Methods Registry {#iana-trust-methods-registry}

IANA is requested to create the "Identity Assertion Trust Methods"
registry with the following fields.

Identifier:
: Short string used as the `method` value. Identifiers MUST use
  characters from `[a-z0-9_]` and SHOULD describe the procedure.

Category:
: One registered category ({{iana-trust-method-categories-registry}}).

Parameters:
: Additional JSON members, their types, and whether each is
  REQUIRED or OPTIONAL.

Change Controller:
: The party responsible for change control.

Reference:
: The specification defining the method.

The designated expert checks that the identifier is unique and
descriptive, the category is registered, and parameter names are
unambiguous when methods are combined. The specification needs
sufficient detail for interoperable evaluation, including lookup
states and cache limits ({{trust-method-spec-requirements}}).

This document registers no methods. {{DAI}} and {{FEDERATION}}
register the first entries.

## Trust Policy Members Registry {#iana-trust-policy-members-registry}

IANA is requested to create the "Identity Assertion Issuer Trust
Policy Members" registry with the following fields.

Member Name:
: JSON member name in the Trust Policy.

Member Description:
: Meaning of the member.

Decision-Affecting:
: Whether the member can affect acceptance ({{terminology}}).

Change Controller:
: The party responsible for change control.

Specification Document:
: The specification defining the member.

The designated expert checks that the name is unique, the
specification defines the semantics and JSON type, and the
registration states whether the member is decision-affecting.
For a decision-affecting member, the specification also describes
how consumers that do not recognize the member behave. If such
consumers have to reject the policy, the extension needs the
`crit` mechanism ({{critical-members}}).

For all initial entries, Decision-Affecting is Yes, the Change
Controller is the IETF, and the Specification Document is
{{trust-policy-document}} of this document.

| Member Name | Member Description |
|-|-|
| `resource_authorization_server` | Issuer identifier of the Resource Authorization Server |
| `authorization_grant_profiles_supported` | Grant profiles covered by the policy |
| `subject_identifier_formats_supported` | Accepted Subject Identifier formats |
| `issuer_trust_methods` | Trust Methods applied to the Assertion Issuer |
| `crit` | Members a consumer needs to understand to process the policy safely |

## Subject Authority Extraction Procedures Registry {#iana-authority-registry}

IANA is requested to create the "Subject Authority Extraction
Procedures" registry with the following fields.

Subject Identifier Format:
: Format identifier, typically from the Security Event Subject
  Identifier Formats registry {{RFC9493}}.

Subject Authority Form:
: Form of the authority identifier, such as a DNS domain or URL host.

Extraction Procedure:
: Reference to the procedure that derives the Subject Authority
  from a Subject Identifier.

Change Controller:
: The party responsible for change control.

The designated expert checks that the format has a well-defined
namespace authority and that the procedure specifies deterministic
extraction and exact matching ({{subject-authority-determination}}).
Specifications defining formats with a namespace authority are
expected to register them here.

The registry has one initial entry.

| Subject Identifier Format | Subject Authority Form | Extraction Procedure | Change Controller |
|-|-|-|-|
| `email` | DNS domain | {{email-extraction}} of this document | IETF |

--- back

# Agent Platform Walkthrough {#example-agent-platform}

This non-normative example uses `domain_authorized_issuer` alone.
Alice signs in to an agent platform through her employer's identity
provider. The platform issues an ID-JAG for `alice@example.com`
to access a tool at `https://toolprovider.example`.

**Publication.** The platform assigns each customer a distinct
issuer identifier. Alice's employer publishes the following DNS
record authorizing its issuer.

~~~
_oauth-issuer-policy.example.com. IN TXT (
    "v=oauth-issuer-policy1;"
    "authority=example.com;"
    "issuer=https://agentprovider.example/example-com" )
~~~

For a shared issuer, the platform would include the `tenant` claim in
each ID-JAG and the employer would use the DNS pointer form to authorize
the issuer and tenant together (Section 9.9 of {{DAI}}).

**Issuance.** The following example shows the ID-JAG payload.

~~~ json
{
  "iss": "https://agentprovider.example/example-com",
  "aud": "https://toolprovider.example",
  "exp": 1780166400, "iat": 1780166100, "jti": "b9c1...",
  "sub": "user-3f81a2", "client_id": "f53f191f9311af35",
  "email": "alice@example.com", "email_verified": true
}
~~~

**Verification.** The tool provider authenticates the client with
`private_key_jwt` and validates the ID-JAG as specified in {{ID-JAG}}. It
derives `example.com` from the verified address and queries
`_oauth-issuer-policy.example.com`. The record lists the exact
`iss` value. Assuming local access checks also pass, the tool
provider issues an access token.

**Rejection.** Now suppose `https://attacker.example` signs an ID-JAG
for the same address and audience using its own key. The signature
verifies, and the ID-JAG contains the `email_verified` claim with the
value `true`. The tool provider still queries the policy for
`example.com`. The policy does not list that issuer, so the tool
provider responds with the `invalid_grant` error code.

# Open Questions {#questions}

These questions are for discussion. The procedures above apply
while the questions remain open. Issue numbers refer to the
[shared tracker](https://github.com/mcguinness/draft-mcguinness-oauth-id-assertion-framework/issues).

| Topic | Question |
|-|-|
| Mixed deployments (#14) | Could bilateral configuration cover domains with no policy? How could a server distinguish absence from a suppressed denial? |
| Client recognition (#47) | What evidence identifies a client named by DNS or one whose registered `client_id` differs from its federation Entity Identifier? |
| Transient failures | Can the Resource Authorization Server signal when to retry without revealing a trust decision? |
| Outbound fetches | Are 20 fetches enough when neither the client nor the issuer has a cached federation chain? |
| Domain boundaries | How can publishers and servers agree on a PSL snapshot when a domain changes status? |
| Terminology | Would a shorter name for the Identity Assertion Issuer Trust Policy clarify who publishes it? |

# Document History

This non-normative appendix will be removed before publication.
Numbers in parentheses refer to closed issues or pull requests in
the same tracker as {{questions}}.

-01

  * Limit the binding to ID-JAG. Require an independent binding between
    the verification key and `iss` (#38). Clarify how the server
    establishes issuer trust (#46) and rely on Section 6.1 of {{ID-JAG}}
    for the multi-tenant `tenant` requirement (#26).
  * Use only authorization server metadata for Trust Policy
    discovery. Remove the Protected Resource Metadata parameter
    and the dedicated well-known URI.
  * Move `openid_federation`, its OpenID Federation 1.1 alignment
    (#20), and client recognition (#32) to {{FEDERATION}} (#38).
    Policies from earlier editor's copies that contain
    `client_trust_methods` need to list it in `crit` so that
    servers implementing only the framework reject them.
  * Move signed-policy processing to {{DAI}}. Remove
    `signed_policy` and the `trust-policy+jwt` media type from
    the Trust Policy (#21).
  * Assign each method to one category and restrict the prohibition
    on fallback between sources to namespace methods (#46). Limit
    each policy to one namespace method (#49). Define how methods
    combine and prohibit published waivers such as monitoring mode
    (#22). Retain only the three defined lookup states.
  * Organize token processing into five steps. Return `invalid_grant`
    by default for failures in steps 1 through 4 and recommend
    client authentication before lookups (#28). Evaluate client
    recognition before the assertion and limit reuse of federation
    evidence to 24 hours (#34).
  * Collect subject resolution rules in {{subject-use}} (#34, #46).
    Require the full A-label email domain for linking. Reject
    domains matched only by the implicit PSL rule. When no namespace
    method applies, restrict use and disclosure of the identifier
    instead of rejecting the assertion solely on that account.
  * Add outbound fetch limits, UTS #46 processing, and key binding
    guidance (#27). Consolidate namespace security guidance and
    move shared hosting guidance to {{DAI}}.
  * Revise the examples and explanatory tables (#29). Move future
    extensions and the FAQ to the tracker (#38). Add {{questions}}.

-00

  * Initial version.
