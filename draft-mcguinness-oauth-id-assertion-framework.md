---
title: "OAuth Trust Framework for JWT Authorization Grants"
abbrev: "JWT Grant Trust Framework"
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
  RFC8725:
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
  OIDC-CORE:
    title: "OpenID Connect Core 1.0 incorporating errata set 2"
    target: https://openid.net/specs/openid-connect-core-1_0.html
    date: 2023-12-15

informative:
  RFC9989:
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
    title: "OpenID Federation Trust Methods for JWT Authorization Grants"
    target: https://datatracker.ietf.org/doc/draft-mcguinness-oauth-id-assertion-federation/
    date: false
  I-D.carleton-workload-authz-grant:
    title: "Workload Authorization Grant"
    target: https://datatracker.ietf.org/doc/draft-carleton-workload-authz-grant/
    date: false
  RFC10092:
  NOAUTH:
    title: "nOAuth: How Microsoft OAuth Misconfiguration Can Lead to Full Account Takeover"
    target: https://www.descope.com/blog/post/noauth
    author:
      - org: Descope
    date: 2023-06-20

---

--- abstract

This document defines how an OAuth authorization server publishes
and enforces its requirements for trusting the issuer of a JWT
authorization grant. The server advertises a JSON Trust Policy in
its metadata and checks the assertion at the token endpoint. This
document binds these rules to the Identity Assertion JWT
Authorization Grant (ID-JAG), and other grant profiles can define
their own bindings. Companion specifications define
methods based on OpenID Federation and on authorization by the
owner of a DNS domain.

--- middle

# Introduction

The Identity Assertion JWT Authorization Grant (ID-JAG) {{ID-JAG}}
is a profile of the JWT bearer grant {{RFC7523}}. A client presents
an identity assertion from one authorization server to another,
the Resource Authorization Server. The Resource Authorization
Server decides whether to trust the issuer for the named subject.
Identity and Authorization Chaining {{RFC10092}} defines how such a
grant crosses trust domains, and this framework defines how the
receiving server evaluates trust in its issuer.

Verifying the issuer's signature does not establish its authority
over an email domain. In the nOAuth account takeover
{{NOAUTH}}, an application linked accounts by an email address
that an attacker could set in another tenant.

ID-JAG requires the Resource Authorization Server to trust the
issuer (Section 4.4.1 of {{ID-JAG}}) and recommends resolving
subjects by email only when it trusts the issuer tenant as
authoritative for those addresses (Section 9.8 of {{ID-JAG}}), but
defines no way to state or check either. Customers typically prove
domain control and configure identity providers separately at each
Resource Authorization Server instead. This document defines a
Trust Policy in which a Resource Authorization Server states the
checks it requires, a rule for combining them, and a mapping from
an email address to the domain that can authorize its issuers.
{{DAI}} lets a domain owner publish the issuers it authorizes, and
{{FEDERATION}} defines checks based on OpenID Federation. The
Resource Authorization Server retains control of account linking
and access.

## Overview {#overview}

Two identity providers in the same federation can each sign an
assertion for `alice@example.com`, but only one has permission from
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
Issuer Authorization Policy published by `example.com` and rejects
the unlisted provider's assertion with `invalid_grant`, even if
`email_verified` is `true`.

Evaluating an assertion can involve five separate questions.

| Question | Answered by |
|-|-|
| Who signed the assertion? | Signature validation and key binding ({{key-binding}}) |
| Is the issuer a recognized member of an ecosystem? | `issuer_authentication` methods |
| May the issuer assert identities in the subject's namespace? | `subject_namespace_authorization` methods |
| Which local account is the subject? | Subject resolution ({{subject-use}}) |
| What access does the client receive? | Local authorization policy |

This framework defines how to answer the first three questions when
applicable and constrains subject resolution. The Resource
Authorization Server determines access under its own policy, and
{{scope-of-namespace-authorization}} lists what a successful
evaluation does not establish.

## Documents in the Family and Scope {#family}

This document defines the trust model ({{delegation-model}}),
Trust Policy ({{trust-policy-document}}), and token endpoint
processing ({{rasp}}). It binds these rules to ID-JAG
({{id-jag-profile}}), and other grant profiles need their own
binding.

- {{DAI}} defines `domain_authorized_issuer` and how a domain owner
  publishes an Issuer Authorization Policy using DNS and optionally
  HTTPS. {{example-agent-platform}} uses this method alone.
- {{FEDERATION}} defines `openid_federation` for issuers and
  `openid_federation_client` for clients presenting assertions.

The `email` format covers users, and other formats can cover
workloads and agents ({{iana-authority-registry}}). Authorization to assert
an identity conveys no authority to attest to attributes such as
employment ({{scope-of-namespace-authorization}}).

This document defines how a Resource Authorization Server evaluates
a Grant Issuer for a subject. Whether the issuer will issue an
assertion for that server is governed by the grant profile; ID-JAG,
for example, requires a trust relationship with the audience
(Section 4.3.3 of {{ID-JAG}}). How the issuer establishes that
trust is outside the scope of this document.

## Relationship to Existing Mechanisms

{{RFC10092}} assumes a trust relationship between the issuing and
receiving trust domains ({{Section 2.1 of RFC10092}}) and lets the
receiving authorization server deny a grant by policy
({{Section 2.4.2 of RFC10092}}). This framework defines how that
server publishes the policy and checks it. Obtaining the grant and
transcribing claims remain governed by {{RFC10092}} and the grant
profile.

WebFinger {{RFC7033}} and OpenID Connect Discovery
{{OIDC-DISCOVERY}} help clients find issuers, whereas this framework
evaluates the issuer of an assertion already received. Appendix A.1
of {{DAI}} compares the domain check with other uses of DNS.

## Conventions

{::boilerplate bcp14-tagged}

# Terminology {#terminology}

This document uses OAuth 2.0 terminology {{RFC6749}}.

Resource Authorization Server:
: The OAuth authorization server that evaluates the assertion and
  issues access tokens for a protected resource.

Assertion:
: A signed statement about a subject that a client presents as an
  authorization grant, typically a JSON Web Token (JWT) {{RFC7519}}.

Grant Issuer:
: The service that issues the assertion. The JWT `iss`
  value is its `issuer` in {{RFC8414}} and {{OIDC-DISCOVERY}}
  metadata and its Entity Identifier in {{OIDF-FEDERATION}}.
  One party, such as an agent platform, can act as both Grant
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
  namespace. The term also denotes that party's identifier, which
  for `email` is the registrable domain.

Trust Policy:
: The Grant Issuer Trust Policy, a JSON document in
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
categories, both of which evaluate the Grant Issuer:

`issuer_authentication`
: Establishes that the issuer identified by the `iss` claim is an
  authentic member of an ecosystem that the Resource Authorization
  Server recognizes.

`subject_namespace_authorization`
: Establishes that the Subject Authority has authorized the issuer
  to assert identities in the subject's namespace.

A Resource Authorization Server accepting assertions about
namespace-bound subjects SHOULD list a namespace method. A Trust
Policy MUST NOT list more than one namespace method object, and a
second object makes the policy malformed (step 1 of {{rasp}}).

Other specifications can register categories
({{iana-trust-method-categories-registry}}), as {{FEDERATION}}
does with `client_recognition` for the client presenting the
assertion.

## Cross-Category Combination Rule {#combination-rule}

The Resource Authorization Server requires every listed category to
pass, and a category passes if at least one method listed in it
succeeds (step 4 of {{rasp}}).

Satisfying one category MUST NOT be treated as satisfying another,
in the Resource Authorization Server's decision or in a Trust Method
specification. Federation membership alone cannot establish
authority over a domain, and a domain's authorization alone cannot
authenticate an issuer.

### Category Applicability {#category-applicability}

Only the listed categories and methods apply. Each category applies
to every grant profile in the Trust Policy. A profile without a
namespace-bound Subject Identifier cannot satisfy a required
namespace method (step 3 of {{rasp}}). The Resource Authorization
Server MUST NOT skip a listed category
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
({{unverified-claim}}), with no preference order or fallback.
If evaluation fails or is Indeterminate, the Resource Authorization
Server MUST NOT try another source within that method.

For `issuer_authentication`, all listed sources are equally
trusted: `openid_federation`, for example, accepts a chain to any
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
  If a method consults several channels for one source, the result
  is Negative only if every channel consulted reports authoritative
  absence.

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
fail closed on Negative and Indeterminate results, neither of which
satisfies the method. A method specification MUST NOT permit treating
Indeterminate as Affirmative.

During an Indeterminate result on the live channel that the method's
specification permits for stale use
({{trust-method-spec-requirements}}), the
Resource Authorization Server MAY rely on previously cached
Affirmative evidence within the method's stale-serving bound.
Repeated failures MUST NOT extend that bound.

# Trust Policy

## Metadata Publication {#metadata-publication}

The Resource Authorization Server advertises the location of its
Trust Policy in its authorization server metadata {{RFC8414}}.

`grant_issuer_trust_policy_uri`
: OPTIONAL. HTTPS URI of the Trust Policy document.

Selection never depends on the assertion. It depends on
authenticated request properties, such as the client, only as an
extension specifies, for example Section 5.3 of {{FEDERATION}}.
When policies vary by client, the Resource Authorization Server
publishes the policy for clients with no prior relationship. It
applies its own configuration rather than retrieving the published
copy ({{integrity}}).

The following authorization server metadata excerpt points to the
policy in {{overview}}.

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
  "grant_issuer_trust_policy_uri":
    "https://api.resource.example/trust-policy"
}
~~~

### Retrieving the Trust Policy

A client retrieves the policy by HTTP GET over HTTPS with TLS
server authentication. The client MUST follow up to five
redirects, all to HTTPS URIs with the same origin as the advertised
URI. A different origin or scheme, a sixth redirect, or a TLS
failure causes retrieval to fail.

The client MUST reject a final response unless it has status
200, a media type of `application/json` or a type with the `+json`
suffix, and a parseable body within the client's size limit.
That limit MUST allow at least 64 KiB. Clients MUST NOT act on a
policy they cannot retrieve and validate.

## Trust Policy Document {#trust-policy-document}

The Trust Policy is an unsigned JSON object ({{integrity}}).
Consumers MUST reject a policy if a required member is missing, a
recognized member has the wrong type or violates its definition, or
a member name occurs twice in any object. They MUST ignore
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

Names refer only to the enclosing object, and each SHOULD name a
member present in that object. For example, Section 5.2 of
{{FEDERATION}} requires `crit` to name `client_trust_methods`
when present. Other policy documents can adopt these rules, as
{{DAI}} does.

## Trust Methods {#trust-methods}

### Trust Method Object Structure {#trust-method-structure}

A Trust Method object is a JSON object with a string member `method`
whose value is a registered identifier
({{iana-trust-methods-registry}}), and the method defines its other
members. An object is malformed if a required member is missing,
has the wrong type, or violates a constraint on its value.
Consumers ignore unrecognized members of a recognized object.

A client discovering capabilities MAY skip unknown methods, but at
the token endpoint an unknown method causes rejection (step 1 of
{{rasp}}).

### Requirements on Trust Method Specifications {#trust-method-spec-requirements}

A Trust Method specification MUST define the following.

- The registered identifier, category, and parameters, including
  each parameter's JSON type and whether it is required.
- The evidence and the procedure for deciding whether the issuer
  satisfies the method for the subject, or whether another party
  evaluated by the category satisfies it.
- For namespace methods, the registered extraction procedures the
  method accepts ({{iana-authority-registry}}) and how it selects
  the evidence source ({{multiple-sources}}).
- Lookup outcomes and failure handling ({{exception-handling}}).
- Evidence lifetimes, which Indeterminate outcomes permit stale use
  and for how long, or a statement that the method does not cache
  evidence.
- For signed evidence, how the signer and verification key are
  bound to the party whose authority the evidence represents,
  through a channel independent of the signed evidence and such
  that a party that controls the evidence or its delivery channel
  cannot substitute either the signer or the key.

A Trust Method specification MUST define how its evidence
identifies the party whose authority it represents, the party
being evaluated, the scope of that authority, and any validity
bounds, and what applies when the evidence omits them.

### Subject Namespace Authorization Methods {#subject-namespace-authorization-methods}

A namespace method uses evidence from the Subject Authority
itself (for example, {{DAI}}). The Subject Authority lists each
authorized issuer directly, and an issuer cannot delegate this
authority to another issuer ({{scope-of-namespace-authorization}}).

## Subject Authority Determination {#subject-authority-determination}

The grant profile binding ({{bindings}}) identifies the claim and
its format, and an assertion uses that format if the claim is
present.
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
`example.com`, while account linking retains `sales.example.com`.

For the `email` format ({{Section 3.2.2 of RFC9493}}), consumers
MUST apply the following steps to the top-level `email` claim.
If any step fails, the identifier is invalid, but the claim still
counts as present for the format check in step 2 of {{rasp}}.

1. Require the top-level `email_verified` claim (Section 5.1 of
   {{OIDC-CORE}}) to be the JSON boolean `true`. Require exactly one
   `@`, a nonempty local part that is not a quoted string, and a
   nonempty domain; the claim's definition governs the address
   syntax, and the local part is not otherwise checked. Remove one
   trailing dot, if present.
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
override the policy of `example.com`, and the `email` procedure
provides no subdomain delegation.

# Trust Policy Processing

The client uses the published Trust Policy to choose an issuer, and
the Resource Authorization Server enforces its own configuration.

## Client Processing {#client-processing}

To select a Grant Issuer, the client follows these steps.

1. Discover the Resource Authorization Server's metadata {{RFC8414}}.
2. Check that `authorization_grant_profiles_supported` lists the
   desired profile (Section 7.2 of {{ID-JAG}}).
3. Retrieve the advertised Trust Policy ({{metadata-publication}})
   and check that its `authorization_grant_profiles_supported` lists
   the desired profile.
4. Determine whether an available issuer can satisfy the policy
   ({{combination-rule}}).
5. Check that the issuer can supply any required Subject Identifier
   in a format the policy accepts.
6. Request the assertion from that issuer.

The policy does not guarantee acceptance of any particular assertion.

## Resource Authorization Server Processing {#rasp}

The following steps apply to an assertion that a grant profile
identifies as its own, where the profile has a binding
({{bindings}}) or is listed in the selected Trust Policy. For
example, the `typ` header parameter identifies an ID-JAG. When a
client presents such an assertion at the token endpoint, the
Resource Authorization Server MUST perform the steps and MUST NOT
process a rejected assertion under another assertion grant. All
lookups follow {{outbound-fetches}}. Other assertion grants are
outside the scope of this document.

1. Select the Trust Policy independently of the assertion
   ({{metadata-publication}}). Validate the policy and group Trust
   Method objects from every member by category. Reject the
   assertion if the policy is malformed or any such object is
   unrecognized, malformed, in the wrong member, or of unknown
   category.

2. Reject the assertion if its grant profile lacks a binding
   ({{bindings}}) or is absent from the policy. Validate the
   assertion under the profile and {{key-binding}}. Signature
   verification can complete in step 4 when a Trust Method supplies
   the key. If the policy
   includes `subject_identifier_formats_supported`, reject any
   unlisted format the assertion uses unless the profile defines
   a different format selection rule.

3. If the policy lists a namespace method, determine the Subject
   Authority ({{subject-authority-determination}}). Reject the
   assertion if the Subject Identifier is missing or extraction
   fails.

4. Check every listed category ({{combination-rule}}), including
   the results of any earlier category checks. Reject the assertion
   unless the party each category evaluates satisfies at least one
   method listed in that category.

5. Resolve the subject under {{subject-use}}. Apply local rules
   for account linking, consent, risk, and authorization, and the
   grant profile's sender-constraining requirements.

To limit unauthenticated lookups, the Resource Authorization Server
SHOULD complete any required client authentication before step 2.
For the same reason, it SHOULD complete signature verification
before retrieving evidence for a namespace method whenever it can.
Category specifications define source selection, timing, and error
precedence: when the policy lists client methods, for example,
Section 5.3 of {{FEDERATION}} requires client authentication and
recognition between steps 1 and 2.

For rejection in steps 1 through 4, the Resource Authorization
Server MUST return `invalid_grant` ({{Section 5.2 of RFC6749}})
unless the grant profile, a listed category, or the failed method
specifies another error. It MUST NOT disclose internal trust
evaluation details to any client in error responses.

### Use of Subject Identifiers {#subject-use}

If required namespace authorization cannot be evaluated, the
Resource Authorization Server MUST NOT use any subject or identity
claim from the assertion for subject resolution, account linking,
or authorization.

For those purposes, the Resource Authorization Server MUST use
only the following identifiers.

- The `iss` and `sub` claims together with any identifiers the
  grant profile requires to distinguish subjects within an issuer
  ({{bindings}}).
- The Subject Identifier evaluated by the namespace method in
  step 4, or one permitted under the local policy rule below.
- Another subject claim, such as `aud_sub` or `sub_id`, only if
  local configuration trusts the issuer for that claim. This
  permission cannot bypass the rules for namespace-bound identifiers,
  and namespace authorization does not establish that trust.

When the policy lists no namespace method, the Resource
Authorization Server MUST NOT use a namespace-bound identifier
for these purposes or convey it as a subject attribute unless
extraction succeeds and local policy independently establishes
the issuer's authority over that namespace. If either condition
fails, the Resource Authorization Server discards the identifier
and continues evaluating the assertion.

For example, an unverified `email` in an ID-JAG fails step 3 if
the policy requires namespace authorization, but with no namespace
method the Resource Authorization Server can still use `iss` and
`sub` with `tenant` when present ({{id-jag-profile}}).

Whenever it links an account by email, the Resource Authorization
Server MUST use the address with its full A-label domain
({{email-extraction}}), because substituting the registrable domain
can link the wrong account.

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

Methods can impose tighter limits, as Section 5.4 of {{DAI}} does
by prohibiting redirects.

## Verification Key Binding {#key-binding}

The Resource Authorization Server MUST bind the verification key
to `iss` independently of the assertion using one of these sources.

- The issuer's `jwks_uri`, located as the grant profile binding
  specifies ({{bindings}}).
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

A binding specifies the following.

- The grant profile identifier and how the Resource Authorization
  Server recognizes the profile's assertions. Grant profiles whose
  assertions the same issuer can sign need mutually exclusive
  validation rules ({{Section 3.12 of RFC8725}}), such as distinct
  `typ` values.
- How the Resource Authorization Server locates the issuer's
  `jwks_uri`, if the profile uses one, and any limit the profile
  places on the key sources in {{key-binding}}.
- How it identifies the subject, including any identifiers that
  distinguish subjects within an issuer, such as a tenant
  ({{subject-use}}).
- The claims that Trust Methods evaluate.

If a namespace method can apply, the binding MUST identify the
claim and format used to determine the Subject Authority.

Equal `iss` and `sub` values alone do not establish that assertions
under different grant profiles identify the same subject.

## ID-JAG {#id-jag-profile}

The profile identifier is `urn:ietf:params:oauth:grant-profile:id-jag`.
The Resource Authorization Server recognizes an ID-JAG by its `typ`
header parameter value, `oauth-id-jag+jwt` (Section 3.1 of
{{ID-JAG}}). Section 4.4 of {{ID-JAG}} governs the token request and
assertion validation. For the issuer trust check in Section 4.4.1 of
{{ID-JAG}}, the Resource Authorization Server applies
{{key-binding}}, locating `jwks_uri` under Section 7.1 of
{{ID-JAG}}, and the Trust Methods in step 4 of {{rasp}}.

The Subject Identifier is the top-level `email` claim (Section 3.1
of {{ID-JAG}}), whose use requires `email_verified` as specified in
{{email-extraction}}; ID-JAG does not require that claim.
Namespace authorization covers only that address. It does not
authorize an identifier in `sub_id`, in any format, or in another
claim, and only `email` determines the format checked in step 2 of
{{rasp}}. The Resource Authorization Server MUST NOT treat `email` or
`email_verified` as proof of the issuer's authority. It uses the
address only for extraction and as {{subject-use}} permits.

If the ID-JAG contains `tenant`, the Resource Authorization Server
MUST use `iss`, `tenant`, and `sub` together whenever it uses `sub`
under {{subject-use}} (Section 6.3 of {{ID-JAG}}).

For multi-tenant issuers, Sections 6.1 and 4.4.1 of {{ID-JAG}}
govern the `tenant` claim and trust in the (`iss`, `tenant`) pair
for the recipient tenant. Namespace authorization of that pair
(step 4b of Section 7 of {{DAI}}) does not establish recipient
tenant trust.

# Security Considerations

Implementations SHOULD follow {{RFC9700}} for grant processing
and client authentication.

## Unverified Claim Exploitation {#unverified-claim}

If a signed assertion contains `email` set to `alice@example.com`
and `tenant_context` set to `attacker.example`, selecting the policy
by `tenant_context` would let the issuer choose who authorizes it
for `example.com`. The `email` procedure uses only the email domain.
New extraction procedures MUST derive the Subject Authority
deterministically from the one claim that carries the Subject
Identifier, without fallback ({{multiple-sources}}).

## Applicability Bypass {#applicability-bypass}

If a legacy flag in the assertion exempted it from a category,
any issuer could set that flag, so migration exceptions belong in
policy selection ({{category-applicability}}).

## Evidence Source Compromise {#authority-source-compromise}

Compromise of a domain registration, policy host, or federation
signing key can make false evidence appear authentic. See Section 9
of {{DAI}} for DNS and HTTPS defenses and Section 7.1 of
{{FEDERATION}} for trust anchor key rollover.

## Scope of Namespace Authorization {#scope-of-namespace-authorization}

Authorization covers only the issuers the Subject Authority lists,
not other federation members, and only for its namespace. The
Resource Authorization Server also relies on the
parties that control the list and the issuer's keys ({{key-binding}}).

- A federation superior can supply the issuer's key source
  (Section 7.2 of {{FEDERATION}}).
- An issuer's metadata operator controls keys obtained through
  its `jwks_uri`.
- A policy host named by a {{DAI}} `uri=` pointer can change the
  list unless the Subject Authority pins the policy's signing key.

From successful Trust Policy evaluation alone, the Resource
Authorization Server MUST NOT infer any of the following.

- The subject exists at the issuer or controls the email local
  part (Section 9.8 of {{DAI}}).
- The subject has a particular employment or enrollment status
  or organizational affiliation.
- The issuer used a particular authentication method or achieved
  a given strength or freshness of authentication.
- The parties agree on account matching, including case, aliases,
  or plus addressing.
- The assertion meets a particular risk, scope, or compliance
  requirement.

Equal `iss` and `sub` values also do not show that the subject still
belongs to the namespace under which an account was established.
When access depends on that namespace, the Resource Authorization
Server checks that the current assertion's namespace authorization
covers it.

For example, `aud_sub` could name an unrelated account even when
`email` passes the namespace check ({{subject-use}}). A compromised
authorized issuer can target any Resource Authorization Server that
trusts it, although the grant profile's audience, replay, and
client-binding checks still apply.

Cached evidence can delay withdrawal (Section 8 of {{DAI}}), and
withdrawal does not revoke outstanding assertions or tokens
({{RFC7009}}, {{RFC7662}}).

## Policy Document Integrity {#integrity}

The Resource Authorization Server MUST serve its Trust Policy
over HTTPS with TLS server authentication. Substitution can mislead
a client choosing an issuer, but the Resource Authorization Server
enforces its own copy.

An Issuer Authorization Policy directly affects acceptance, and its
method defines integrity protection (for example, Section 4.1 of
{{DAI}}).

## Downgrade Attacks {#downgrade}

A client can choose an issuer that satisfies only the weakest
method in a category. The Resource Authorization Server MUST
enforce any additional requirements for the client, subject,
or scope at the token endpoint, even if the published Trust
Policy omits them ({{combination-rule}}).

## Trust Policy Caching {#caching}

Consumers apply {{RFC9111}} subject to a local maximum lifetime.
They MUST NOT rely on a cached or mirrored Trust Policy beyond
its HTTP cache lifetime. Methods set separate limits for evidence
({{trust-method-spec-requirements}}).

# Privacy Considerations

Published trust anchors and methods can reveal relationships
between deployments. Operators SHOULD publish only what clients
need to decide whether to request an assertion. Because any client
can retrieve the Trust Policy, it suits ecosystem-level criteria,
such as trust anchors and required methods, rather than issuer
allow lists. Section 9.7 of {{ID-JAG}} likewise keeps issuer allow
lists out of `authorization_grant_profiles_supported` and requires
client authentication before disclosing issuer-specific acceptance
information.

DNS resolvers and policy hosts learn the domain being checked
(Section 10 of {{DAI}}). Resource Authorization Servers SHOULD
treat the relationship between a Subject Authority and a Grant
Issuer as sensitive and avoid including full Subject Identifiers in
URLs, logs, or telemetry.

# Internationalization Considerations

{{email-extraction}} supports internationalized domains. Local
parts requiring SMTPUTF8 {{RFC6530}} are outside its scope, but the
domain of such an address undergoes the same processing.
Visually similar domains can have different A-labels, so
applications that display addresses for account linking need to
account for this risk even when domain comparison is exact.

# IANA Considerations

This document requests one registration in the OAuth Authorization
Server Metadata registry and four new registries in the OAuth
Parameters registry group. All four new registries use the
Specification Required policy ({{Section 4.6 of RFC8126}}).

## OAuth Authorization Server Metadata Registry

IANA is requested to register the following parameter under
{{RFC8414}}.

Metadata Name:
: `grant_issuer_trust_policy_uri`

Metadata Description:
: HTTPS URI of the Resource Authorization Server's Grant Issuer
  Trust Policy.

Change Controller:
: IETF

Specification Document:
: {{metadata-publication}} of this document

## JWT Grant Trust Method Categories Registry {#iana-trust-method-categories-registry}

IANA is requested to create the "JWT Grant Trust Method Categories"
registry. Each entry contains a Category Name using
characters from `[a-z0-9_]`, a Description of the trust question,
a Change Controller, and a Specification Document.

The designated expert checks that the category identifies a
distinct trust question and the evidence that answers it.
The expert SHOULD reject a category that merely renames or
subdivides an existing one ({{combination-rule}}).

For both initial entries, the Change Controller is the IETF and
the Specification Document is {{trust-method-categories}} of this
document.

| Category Name | Description |
|-|-|
| `issuer_authentication` | Establishes that the Grant Issuer is an authentic member of a recognized ecosystem |
| `subject_namespace_authorization` | Establishes that the namespace owner authorizes the Grant Issuer to assert identities in that namespace |

## JWT Grant Trust Methods Registry {#iana-trust-methods-registry}

IANA is requested to create the "JWT Grant Trust Methods"
registry. Each entry contains an Identifier (the `method` value),
one registered Category ({{iana-trust-method-categories-registry}}),
Parameters (JSON names, types, and whether each is required),
a Change Controller, and a Reference to the defining specification.
Identifiers MUST use only characters from `[a-z0-9_]`.

The designated expert checks that the identifier is unique and
descriptive, the category is registered, and parameter names are
unambiguous when methods are combined. The specification needs
sufficient detail for interoperable evaluation, including lookup
states and cache limits ({{trust-method-spec-requirements}}).
If an extension adds to a registered method a parameter that
narrows acceptance, the extended method needs a new identifier,
because consumers ignore unrecognized members of a recognized
method object ({{trust-method-structure}}).

This document registers no methods, leaving the first entries to
{{DAI}} and {{FEDERATION}}.

## Grant Issuer Trust Policy Members Registry {#iana-trust-policy-members-registry}

IANA is requested to create the "Grant Issuer Trust Policy
Members" registry. Each entry contains a Member Name,
Member Description, Decision-Affecting flag ({{terminology}}),
Change Controller, and Specification Document.

The designated expert checks name uniqueness, semantics, JSON type,
and the Decision-Affecting flag. For a decision-affecting member,
the specification describes how consumers that do not recognize it
behave. If such consumers need to reject the policy, the
specification requires `crit` to name the member
({{critical-members}}).

For all initial entries, Decision-Affecting is Yes, the Change
Controller is the IETF, and the Specification Document is
{{trust-policy-document}} of this document.

| Member Name | Member Description |
|-|-|
| `resource_authorization_server` | Issuer identifier of the Resource Authorization Server |
| `authorization_grant_profiles_supported` | Grant profiles covered by the policy |
| `subject_identifier_formats_supported` | Accepted Subject Identifier formats |
| `issuer_trust_methods` | Trust Methods applied to the Grant Issuer |
| `crit` | Members a consumer needs to understand to process the policy safely |

## Subject Authority Extraction Procedures Registry {#iana-authority-registry}

IANA is requested to create the "Subject Authority Extraction
Procedures" registry with the fields shown below. The Subject
Identifier Format typically comes from {{RFC9493}}, and the
Extraction Procedure references the specification defining the
mapping.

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

In this example the tool provider requires only
`domain_authorized_issuer`. An agent platform assigns Alice's
employer a distinct issuer identifier, which the employer
authorizes by publishing this DNS record.

~~~
_oauth-issuer-policy.example.com. IN TXT (
    "v=oauth-issuer-policy1;"
    "authority=example.com;"
    "issuer=https://agentprovider.example/example-com" )
~~~

For a shared issuer, the employer would authorize the issuer and
tenant together using the DNS pointer form (Section 9.9 of {{DAI}}).

The platform issues an ID-JAG with the following payload.

~~~ json
{
  "iss": "https://agentprovider.example/example-com",
  "aud": "https://toolprovider.example",
  "exp": 1780166400, "iat": 1780166100, "jti": "b9c1...",
  "sub": "user-3f81a2", "client_id": "f53f191f9311af35",
  "email": "alice@example.com", "email_verified": true
}
~~~

The tool provider authenticates the client with `private_key_jwt`
and validates the ID-JAG. It derives `example.com` from the verified
address and queries `_oauth-issuer-policy.example.com`. The record
lists the exact `iss` value, so if local access checks pass, the
tool provider issues an access token.

An assertion from `https://attacker.example` for the same address
and audience fails the namespace check even if its signature
verifies, and the tool provider returns `invalid_grant`.

# Open Questions {#questions}
{: removeInRFC="true"}

Please discuss these questions on the OAuth mailing list
(oauth@ietf.org). Each question links to its GitHub issue.

## Requirements by Grant Profile
{: toc="exclude"}

How can a server advertise different requirements for ID-JAG and
Workload Authorization Grants {{I-D.carleton-workload-authz-grant}}
without letting an issuer bypass a required category by switching
profiles ({{category-applicability}})?
[Issue #81](https://github.com/mcguinness/draft-mcguinness-oauth-id-assertion-framework/issues/81)

## Grants Outside the Trust Policy
{: toc="exclude"}

If a server accepts other JWT grants from the same issuer, which
safeguards should apply when a grant lacks the ID-JAG `typ` value
({{rasp}})?
[Issue #75](https://github.com/mcguinness/draft-mcguinness-oauth-id-assertion-framework/issues/75)

## Identifier-Scoped Requirements
{: toc="exclude"}

Should a Trust Policy be able to require namespace authorization
only when a server uses an identifier ({{subject-use}})? For
example, a server could require it to link accounts by email but
recognize a returning user without an email address.
[Issue #82](https://github.com/mcguinness/draft-mcguinness-oauth-id-assertion-framework/issues/82)

## Issuer Trust and Registration
{: toc="exclude"}

When can satisfying a Trust Policy establish the trust assumed
for single sign-on (Section 2.1 of {{ID-JAG}}) or replace issuer
registration (Section 6 of {{I-D.carleton-workload-authz-grant}})?
[Issue #83](https://github.com/mcguinness/draft-mcguinness-oauth-id-assertion-framework/issues/83)

## Mixed Deployments
{: toc="exclude"}

When can a server rely on bilateral configuration without letting
an attacker bypass a domain's denial by suppressing its policy?
[Issue #14](https://github.com/mcguinness/draft-mcguinness-oauth-id-assertion-framework/issues/14)

## Issuer Verification Keys
{: toc="exclude"}

Should only Trust Methods that evaluate the Grant Issuer be able
to authenticate a source of issuer keys ({{key-binding}}), even
when the issuer and client are the same entity?
[Issue #76](https://github.com/mcguinness/draft-mcguinness-oauth-id-assertion-framework/issues/76)

## Client Recognition
{: toc="exclude"}

Should the definitions of `client_recognition` and
`client_trust_methods` move from {{FEDERATION}} to this framework
so other client recognition methods can use them directly?
[Issue #84](https://github.com/mcguinness/draft-mcguinness-oauth-id-assertion-framework/issues/84)

## Transient Failures
{: toc="exclude"}

How can a server tell a client when to retry a failed request
without disclosing the trust decision ({{rasp}})?
[Issue #85](https://github.com/mcguinness/draft-mcguinness-oauth-id-assertion-framework/issues/85)

## Outbound Fetch Limit
{: toc="exclude"}

Is the recommended limit of 20 fetches ({{outbound-fetches}})
sufficient when the server needs to retrieve both the issuer's
and the client's federation chains?
[Issue #86](https://github.com/mcguinness/draft-mcguinness-oauth-id-assertion-framework/issues/86)

## Public Suffix List Updates
{: toc="exclude"}

How can publishers and verifiers agree on a Public Suffix List
snapshot when a change would yield different Subject Authorities
for the same address ({{psl-versioning}})?
[Issue #87](https://github.com/mcguinness/draft-mcguinness-oauth-id-assertion-framework/issues/87)

## Organizational Domain
{: toc="exclude"}

Should email extraction use the Public Suffix List or a DNS tree
walk like the one DMARC uses (Section 4.10 of {{RFC9989}})?
[Issue #5](https://github.com/mcguinness/draft-mcguinness-oauth-id-assertion-framework/issues/5)

## Policy Name
{: toc="exclude"}

Would a shorter name for the Grant Issuer Trust Policy make it
clearer that the Resource Authorization Server publishes it?
[Issue #88](https://github.com/mcguinness/draft-mcguinness-oauth-id-assertion-framework/issues/88)

# Document History

This non-normative appendix will be removed before publication.
Numbers in parentheses refer to issues and pull requests in the
[shared tracker](https://github.com/mcguinness/draft-mcguinness-oauth-id-assertion-framework/issues).

-01

  * Retitle for JWT authorization grants, with ID-JAG as the only
    binding, removing the generic JWT bearer binding (#38). Rename
    the Assertion Issuer to the Grant Issuer, the metadata parameter
    `identity_assertion_trust_policy_uri` to
    `grant_issuer_trust_policy_uri`, and the registries. List what a
    binding specifies, and state how the ID-JAG binding recognizes
    an ID-JAG.
  * Split the family. Move the OpenID Federation methods and the
    federation walkthrough to {{FEDERATION}} (#20, #38), which also
    defines client recognition (#32). Move the signed Issuer
    Authorization Policy, the `issuer-authorization-policy+jwt`
    media type, and shared hosting guidance to {{DAI}} (#21). Remove
    the signed Trust Policy and the `trust-policy+jwt` media type.
  * Discover the Trust Policy only through authorization server
    metadata, removing the Protected Resource Metadata parameter and
    the well-known URI (#49). Reject a policy with any invalid
    recognized member.
  * Revise Trust Method categories, their combination, and the three
    lookup states. A namespace method classifies an explicit denial
    as Affirmative (#46). Prohibit published waivers (#22), allow at
    most one namespace method (#49), and prohibit fallback within it
    (#46).
  * Define five processing steps with `invalid_grant` as the default
    error in steps 1 through 4. Recommend early client
    authentication (#28) and signature verification before namespace
    lookups, never retry a failed assertion under another grant, and
    withhold trust evaluation details from every client (#34).
  * Limit which subject claims can be used (#34, #46). Link accounts
    by the full A-label domain, and reject domains matched only by
    the implicit PSL rule. With no namespace method, discard an
    unusable identifier and continue.
  * Add outbound fetch limits and bind verification keys to `iss`
    (#27, #46). Recommend keeping full Subject Identifiers out of
    URLs, logs, and telemetry.
  * Relate the framework to {{RFC10092}}, which leaves trust in the
    grant issuer to the receiving server's policy. Refer to
    {{ID-JAG}} for grant validation and `tenant` (#26), to {{UTS46}}
    and {{PSL}} for domain processing, and to {{OIDC-CORE}} for
    `email_verified`.
  * Revise examples (#29), move the FAQ and future extensions to the
    tracker (#38), remove the design rationale and observability
    guidance, add {{questions}}, and shorten the text.

-00

  * Initial version.
