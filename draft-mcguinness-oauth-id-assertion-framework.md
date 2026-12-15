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
  RFC7523:
  RFC8414:
  RFC9493:
  RFC9700:
  RFC9111:
  RFC8126:
  ID-JAG:
    title: "Identity Assertion JWT Authorization Grant"
    target: https://datatracker.ietf.org/doc/draft-ietf-oauth-identity-assertion-authz-grant/
    date: false
  PSL:
    title: "Public Suffix List Format and Formal Algorithm"
    target: https://github.com/publicsuffix/list/wiki/Format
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
  RFC6530:
  RFC7009:
  RFC7033:
  RFC7662:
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
Identity Assertion JWT Authorization Grant (ID-JAG). The server
advertises a JSON Trust Policy in its metadata and checks the
assertion at the token endpoint. Companion specifications define
methods based on OpenID Federation and on authorization by the
owner of a DNS domain.

--- middle

# Introduction

The Identity Assertion JWT Authorization Grant (ID-JAG) {{ID-JAG}}
is a profile of the JWT bearer grant {{RFC7523}}. A client presents
an identity assertion from one authorization server to another,
the Resource Authorization Server. The Resource Authorization
Server decides whether to trust the issuer for the named subject,
including across trust domains {{I-D.ietf-oauth-identity-chaining}}.

Verifying the issuer's signature does not establish its authority
over an email domain. In the nOAuth account takeover
{{NOAUTH}}, an application linked accounts by an email address
that an attacker could set in another tenant.

Customers typically prove domain control and configure identity
providers separately at each Resource Authorization Server. With
this framework, the domain owner can publish its authorized issuers
and tenants once. Each Resource Authorization Server defines the
checks it requires in a Trust Policy and retains control of account
linking and access.

## Overview {#overview}

Two identity providers in the same federation can each sign an
assertion for `alice@example.com`. Only one has permission from
the owner of `example.com`. The following Trust Policy requires
both federation membership and the domain owner's authorization.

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

Both signatures verify under keys bound to the issuers by the
federation. The Resource Authorization Server also checks the
Issuer Authorization Policy published by `example.com`. It rejects
the unlisted provider's assertion with `invalid_grant`, even if
`email_verified` is `true`.

## Documents in the Family and Scope {#family}

This document defines the trust model ({{delegation-model}}),
Trust Policy ({{trust-policy-document}}), and token endpoint
processing ({{rasp}}). It binds these rules to ID-JAG
({{id-jag-profile}}). Other grant profiles need their own binding.

- {{DAI}} defines `domain_authorized_issuer` and how a domain owner
  publishes an Issuer Authorization Policy using DNS and optionally
  HTTPS. {{example-agent-platform}} uses this method alone.
- {{FEDERATION}} defines `openid_federation` for issuers and
  `openid_federation_client` for clients presenting assertions.

The `email` format covers users. Other formats can cover workloads
and agents ({{iana-authority-registry}}). Authorization to assert
an identity conveys no authority to attest to attributes such as
employment ({{scope-of-namespace-authorization}}).

## Relationship to Existing Mechanisms

WebFinger {{RFC7033}} and OpenID Connect Discovery
{{OIDC-DISCOVERY}} help clients find issuers. This framework
evaluates the issuer of an assertion already received. Appendix A.1
of {{DAI}} compares the domain check with other uses of DNS.

## Conventions

{::boilerplate bcp14-tagged}

# Terminology {#terminology}

This document uses OAuth 2.0 terminology {{RFC6749}}.

Resource Authorization Server:
: The OAuth authorization server that evaluates the identity
  assertion and issues access tokens for a protected resource.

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
: A party that processes either policy. Unless stated otherwise,
  consumer requirements apply both to clients discovering a policy
  and to Resource Authorization Servers evaluating assertions.

Decision-affecting member:
: A policy member that can affect acceptance of an assertion.
  Registered members are decision-affecting unless their registration
  says otherwise or they serve only to record publication time or
  carry a signature over other members.

# Trust Model {#delegation-model}

A Trust Method evaluates evidence, such as a federation trust chain
or an Issuer Authorization Policy. An evidence source is the trust
anchor, registry, publication channel, or local configuration from
which the Resource Authorization Server accepts that evidence.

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

A Resource Authorization Server accepting assertions about
namespace-bound subjects SHOULD list a namespace method. A Trust
Policy MUST NOT list more than one namespace method object.
A second object makes the policy malformed (step 1 of {{rasp}}).

Other specifications can register categories
({{iana-trust-method-categories-registry}}). For example,
{{FEDERATION}} registers `client_recognition` for the client
presenting the assertion.

## Cross-Category Combination Rule {#combination-rule}

Every listed category must pass. A category passes if at least one
method listed in it succeeds (step 4 of {{rasp}}).

The Resource Authorization Server MUST NOT count satisfaction of one
category toward another. Federation membership alone cannot establish
authority over a domain. A domain's authorization alone cannot
authenticate an issuer.

### Category Applicability {#category-applicability}

Only the categories and methods listed in the Trust Policy apply.
The Resource Authorization Server MUST NOT skip a listed category
based on what the assertion contains or omits. Local policy can
require additional methods ({{downgrade}}).

Trust Method specifications MUST NOT make a category's applicability
depend on the assertion or define a published state that lets an
unauthorized issuer satisfy it. For example, a domain owner cannot
waive a required check by publishing a monitoring policy.

## Multiple Evidence Sources Within a Category {#multiple-sources}

A namespace method specification MUST define which inputs select
the evidence source. The same inputs always select exactly one
source or produce the same failure, regardless of any other input
({{unverified-claim}}). There is no preference order or fallback.
If evaluation fails or is Indeterminate, the Resource Authorization
Server MUST NOT try another source within that method.

For `issuer_authentication`, all listed sources are equally
trusted. For example, `openid_federation` accepts a chain to any
listed trust anchor (Section 3.2 of {{FEDERATION}}).

## Lookup States and Fail-Closed {#exception-handling}

A successful lookup can return evidence that denies authorization.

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
: The channel authoritatively reports that evidence is absent.
  If a method consults several channels for one source, every
  channel consulted must report authoritative absence.

Indeterminate:
: The lookup established neither result. Retrieval or validation
  of the evidence as a whole may have failed. This result says
  nothing about the publisher's intent.

A namespace method MUST classify an explicit denial as Affirmative
evidence that does not authorize the issuer. Other methods specify
whether a denial is Negative or an Affirmative retrieval of a denial.

### Fail-Closed Requirements {#fail-closed-requirements}

The Resource Authorization Server MUST assign each lookup one
state before deciding whether to accept an assertion. It MUST
fail closed on Negative and Indeterminate results. Neither satisfies
the method. A method specification MUST NOT permit treating
Indeterminate as Affirmative.

During a transient Indeterminate result on the live channel, the
Resource Authorization Server MAY rely on previously cached
Affirmative evidence within the method's stale-serving bound.
Repeated failures MUST NOT extend that bound.

# Trust Policy

## Metadata Publication {#metadata-publication}

The Resource Authorization Server advertises the location of its
Trust Policy in its authorization server metadata {{RFC8414}}.

`identity_assertion_trust_policy_uri`
: OPTIONAL. HTTPS URI of the Trust Policy document.

If policies vary by client, the Resource Authorization Server
publishes the policy for clients with no prior relationship.
Selection is independent of authenticated request properties
unless an extension specifies how to use them, as in Section 5.3
of {{FEDERATION}}.

The metadata below points to the policy in {{overview}}.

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

A consumer retrieves the policy by HTTP GET over HTTPS with TLS
server authentication. It MUST follow up to five redirects, all
to HTTPS URIs with the same origin as the advertised URI.
A different origin or scheme, a sixth redirect, or a TLS failure
causes retrieval to fail.

The consumer MUST reject a final response unless it has status
200, a media type of `application/json` or a type with the `+json`
suffix, and a parseable body within the consumer's size limit.
That limit MUST allow at least 64 KiB. Consumers MUST NOT act on a
policy they cannot retrieve and validate.

## Trust Policy Document {#trust-policy-document}

The Trust Policy is an unsigned JSON object ({{integrity}}).
Consumers MUST reject a policy with a missing or mistyped required
member or duplicate member names at any level. They MUST ignore
unknown members unless `crit` names them ({{critical-members}}).

### Members

`resource_authorization_server`
: REQUIRED. The issuer identifier of the Resource Authorization
  Server. It MUST exactly match `issuer` in its metadata {{RFC8414}}.

`authorization_grant_profiles_supported`
: REQUIRED. Array of grant profile identifiers (Section 7.2 of
  {{ID-JAG}}). If the metadata includes the parameter of the same
  name, each identifier MUST also appear in that parameter.

`subject_identifier_formats_supported`
: OPTIONAL. Array of accepted Subject Identifier format names
  from {{RFC9493}} or other specifications. A method can further
  restrict the formats it accepts.

`issuer_trust_methods`
: REQUIRED. Nonempty array of Trust Method objects ({{trust-methods}})
  from the `issuer_authentication` or
  `subject_namespace_authorization` category. An object from any
  other category makes the policy malformed.

`crit`
: OPTIONAL. Array of member names that consumers need to
  understand ({{critical-members}}).

## Critical Members {#critical-members}

No member is critical by default. If `crit` is present, a consumer
MUST reject the document as malformed in any of these cases.

- Its value is not a nonempty array of strings.
- It names itself.
- It names a member the consumer does not recognize or cannot
  process.

Names refer only to the enclosing object. Each SHOULD name a
member present in that object. For example, Section 5.2 of
{{FEDERATION}} requires `crit` to name `client_trust_methods`
when present. Other policy documents can adopt these rules, as
{{DAI}} does.

## Trust Methods {#trust-methods}

### Trust Method Object Structure {#trust-method-structure}

A Trust Method object is a JSON object with a string member `method`
whose value is a registered identifier
({{iana-trust-methods-registry}}). The method defines its other
members. An object is malformed if a required member is missing,
has the wrong type, or violates a constraint on its value.
Consumers ignore unrecognized members of a recognized object.

A client discovering capabilities MAY skip unknown methods.
At the token endpoint, an unknown method causes rejection
(step 1 of {{rasp}}).

### Requirements on Trust Method Specifications {#trust-method-spec-requirements}

A Trust Method specification MUST define the following.

- The registered identifier, category, and parameters, including
  each parameter's JSON type and whether it is required.
- The evidence and the procedure for deciding whether the issuer
  satisfies the method for the subject, or whether another party
  evaluated by the category satisfies it.
- For namespace methods, the deterministic mapping from Subject
  Identifier to Subject Authority ({{multiple-sources}}).
- Lookup outcomes and failure handling ({{exception-handling}}).
- Evidence lifetimes and limits on stale use, or a statement
  that the method does not cache evidence.
- For signed evidence, how an independent channel binds the
  signer and key to the party whose authority the evidence
  represents. The binding prevents anyone controlling the evidence
  or its delivery channel from substituting either the signer or
  the key.

Evidence about an Assertion Issuer MUST identify the party whose
authority it represents, the Assertion Issuer, the claim type or
scope covered, and any applicable validity bounds.

### Subject Namespace Authorization Methods {#subject-namespace-authorization-methods}

A namespace method uses evidence from the Subject Authority
itself (for example, {{DAI}}). The Subject Authority lists each
authorized issuer directly. An issuer cannot delegate this
authority to another issuer ({{scope-of-namespace-authorization}}).

## Subject Authority Determination {#subject-authority-determination}

The grant profile binding ({{bindings}}) identifies the claim and
its format. An assertion uses that format if the claim is present.
For every use of a namespace-bound Subject Identifier, the Resource
Authorization Server applies the registered extraction procedure
for that format ({{iana-authority-registry}}).
An unregistered format yields no Subject Authority.

Consumers MUST match the resulting Subject Authority exactly unless
the extraction procedure explicitly permits another comparison.
Step 3 of {{rasp}} and {{subject-use}} specify the consequences of
extraction failure.

### Email Extraction {#email-extraction}

For `alice@sales.example.com`, the Subject Authority is
`example.com`. Account linking retains `sales.example.com`.

For the `email` format ({{Section 3.2.2 of RFC9493}}), consumers
MUST apply the following steps to the top-level `email` claim.
If any step fails, the identifier is invalid. The claim still
counts as present for the format check in step 2 of {{rasp}}.

1. Require the top-level `email_verified` claim to be the JSON
   boolean `true`. Require exactly one `@`, an unquoted local part,
   and a nonempty domain. Remove one trailing dot, if present.
2. Convert the domain to A-label form using `ToASCII`
   (Section 4.2 of {{UTS46}}). Set `Transitional_Processing` and
   `IgnoreInvalidPunycode` to false and all other flags to true.
   Fail on any error.
3. The Subject Authority is the registrable domain determined by
   the Public Suffix List (PSL) algorithm {{PSL}} using both the
   ICANN and PRIVATE divisions. Fail if the domain is itself a
   public suffix or only the implicit default rule matches.

Compare A-labels using case-insensitive ASCII comparison.

### Public Suffix List Versioning {#psl-versioning}

Different PSL snapshots can select different authorities for the
same address. Consumers SHOULD use a snapshot no older than 30 days.
Verifiers that need identical results SHOULD agree on a snapshot.

### Subdomain Authority {#subdomain-authority}

Control of `sales.example.com` alone confers no authority to
override the policy of `example.com`. The `email` procedure
provides no subdomain delegation.

# Trust Policy Processing

The client uses the published Trust Policy to choose an issuer.
The Resource Authorization Server enforces its own configuration.

## Client Processing {#client-processing}

To select an Assertion Issuer, the client follows these steps.

1. Discover the Resource Authorization Server's metadata {{RFC8414}}.
2. Check that `authorization_grant_profiles_supported` lists the
   desired profile (Section 7.2 of {{ID-JAG}}).
3. Retrieve the advertised Trust Policy ({{metadata-publication}}).
4. Determine whether an available issuer can satisfy the policy
   ({{combination-rule}}).
5. Check that the issuer can supply any required Subject Identifier
   in a format the policy accepts.
6. Request the identity assertion from that issuer.

The policy does not guarantee acceptance of any particular assertion.

## Resource Authorization Server Processing {#rasp}

At the token endpoint, the Resource Authorization Server MUST
perform the following steps. All lookups follow {{outbound-fetches}}.

1. Select the Trust Policy independently of the assertion
   ({{metadata-publication}}). Validate the policy and group Trust
   Method objects from every member by category. Reject the
   assertion if the policy is malformed or any such object is
   unrecognized, malformed, in the wrong member, or of unknown
   category.

2. Reject the assertion if its grant profile lacks a binding
   ({{bindings}}) or is absent from the policy. Validate the
   assertion under the profile and {{key-binding}}. If the policy
   includes `subject_identifier_formats_supported`, reject any
   unlisted format the assertion uses unless the profile defines
   a different format selection rule.

3. If the policy lists a namespace method, determine the Subject
   Authority ({{subject-authority-determination}} or an equivalent
   registry). Reject the assertion if the Subject Identifier is
   missing or extraction fails.

4. Check every listed category ({{combination-rule}}), including
   the results of any earlier category checks. Reject the assertion
   unless the party each category evaluates satisfies at least one
   method listed in that category.

5. Resolve the subject under {{subject-use}}. Apply local rules
   for account linking, consent, risk, and authorization, and the
   grant profile's sender-constraining requirements.

To limit unauthenticated lookups, the Resource Authorization Server
SHOULD complete any required client authentication before step 2.
Category specifications define source selection, timing, and error
precedence. When the policy lists client methods, Section 5.3 of
{{FEDERATION}} requires client authentication and recognition
between steps 1 and 2.

For rejection in steps 1 through 4, the Resource Authorization
Server MUST return `invalid_grant` ({{Section 5.2 of RFC6749}})
unless the grant profile, a listed category, or the failed method
specifies another error. It MUST NOT disclose trust evaluation
details to public clients in error responses.

### Use of Subject Identifiers {#subject-use}

If required namespace authorization cannot be evaluated, the
Resource Authorization Server MUST NOT use any subject or identity
claim from the assertion for subject resolution, account linking,
or authorization.

For those purposes, the Resource Authorization Server MUST use
only the following identifiers.

- The `iss` and `sub` claims together, including `tenant` when
  present (Section 6.3 of {{ID-JAG}}).
- The Subject Identifier evaluated by the namespace method in
  step 4, or one permitted under the local policy rule below.
- Another subject claim, such as `aud_sub` or `sub_id`, only if
  local configuration trusts the issuer for that claim. This
  permission cannot bypass the rules for namespace-bound identifiers.

When the policy lists no namespace method, the Resource
Authorization Server MUST NOT use a namespace-bound identifier
for these purposes or convey it as a subject attribute unless
extraction succeeds and local policy independently establishes
the issuer's authority over that namespace. If either condition
fails, the Resource Authorization Server discards the identifier
and continues evaluating the assertion.

For example, an unverified `email` fails step 3 if the policy
requires namespace authorization. With no namespace method, the
Resource Authorization Server can still use `iss` and `sub` with
`tenant` when present.

Whenever it links an account by email, the Resource Authorization
Server MUST use the address with its full A-label domain
({{email-extraction}}). Substituting the registrable domain can
link the wrong account.

## Outbound Fetches {#outbound-fetches}

For issuer metadata, key sets, and Trust Method evidence, the
Resource Authorization Server MUST enforce the following limits.

- Connect only to globally routable addresses unless local
  configuration explicitly permits another range. Use the address
  checked for the connection, without resolving the name again.
- Set a timeout and a response size limit for each fetch.
- Bound the number of fetches per token request, counting each
  redirect hop separately. A limit of at most 20 is RECOMMENDED.
  A lookup that would exceed the limit is Indeterminate.

Methods can impose tighter limits. Section 4.4 of {{DAI}}, for
example, prohibits redirects.

## Verification Key Binding {#key-binding}

The Resource Authorization Server MUST bind the verification key
to `iss` independently of the assertion using one of these sources.

- The issuer's `jwks_uri`, located under Section 7.1 of {{ID-JAG}}.
- Local configuration for that issuer.
- A key source authenticated by a Trust Method satisfied in step 4
  of {{rasp}}.

A key or location supplied in a JOSE header parameter such as
`jwk`, `jku`, or `x5u` is usable only if one of these sources
authenticates it.

If a method restricts the key source, the Resource Authorization
Server MUST NOT count that method as satisfied unless the signature
verifies under a key it permits. Verification can complete in
step 4 when the method resolves the key (Section 4 of {{FEDERATION}}).

# Grant Profile Bindings {#bindings}

A binding identifies the grant profile and the claims that Trust
Methods evaluate. If a namespace method can apply, the binding
MUST identify the claim and format used to determine the Subject
Authority. This document defines one binding.

## ID-JAG {#id-jag-profile}

The profile identifier is `urn:ietf:params:oauth:grant-profile:id-jag`.
Section 4.4 of {{ID-JAG}} governs the token request and assertion
validation. For the issuer trust check in Section 4.4.1 of
{{ID-JAG}}, apply {{key-binding}} and the Trust Methods in step 4
of {{rasp}}.

The Subject Identifier is the top-level `email` claim. Its use
requires `email_verified` as specified in {{email-extraction}}.
The Resource Authorization Server MUST NOT treat either claim as
proof of the issuer's authority. It uses the address only for
extraction and as {{subject-use}} permits.

For multi-tenant issuers, Sections 6.1 and 4.4.1 of {{ID-JAG}}
govern the `tenant` claim and trust in the (`iss`, `tenant`) pair
for the recipient tenant. Namespace authorization of that pair
(Appendix C.6 of {{DAI}}) does not establish recipient tenant trust.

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
