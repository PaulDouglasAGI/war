# Report 54: 120 White-Label Partner Domains Disclosed in Public JS Bundle

**Date:** 2026-12-09  
**Severity:** Low  
**CVSS:** 3.7 (AV:N/AC:H/PR:N/UI:N/S:U/C:L/I:N/A:N)  
**Component:** CT Frontend Bundle  
**CWE:** CWE-200 (Exposure of Sensitive Information)

## Summary

The publicly accessible CT frontend JavaScript bundle (`GuestPay-BYQ33I6M.js`) exposes a hardcoded list of 120 white-label partner domain names including their brand color configurations. This reveals the full list of businesses powered by Northwest Registered Agent's white-label infrastructure.

## Location

```
https://ct-frontend.corporatetools.com/builds/2.56.99/4bf5c5ed41e31ea70506fb9748bfa1f287f2cd6b/assets/GuestPay-BYQ33I6M.js
```

## Discovery

The bundle contains a hardcoded object mapping domain names to brand colors used for rendering guest pay pages:

```javascript
{
  "harborcompliance.com": {primary: "#1B3A5A", secondary: "#FF6B00"},
  "incorporate.me": {primary: "#...", secondary: "#..."},
  "formed.com": {...},
  // ... 120 total entries
}
```

## Disclosed Partner Domains (120)

The following partner brands were enumerated from the bundle:

49dollaridahoregisteredagent.com, 49dollarmontanaregisteredagent.com, abestregisteredagent.com, activefilings.com, alabamaregisteredagent.com, alaskaregisteredagent.com, aregisteredagent.com, arizonaregisteredagent.com, arizonastatutoryagent.net, arkansasregisteredagent.com, awesomewyomingregisteredagent.com, beneficialowner.com, bestdelawareregisteredagents.com, bestwyomingregisteredagent.com, cacorporateagents.com, california-registered-agent.net, californiaagentforserviceofprocess.com, californiaregisteredagent.com, californiaregisteredagent.net, californiaregisteredagents.net, cheapestdelawareregisteredagent.com, coloradollcs.com, coloradoregisteredagent.com, commercialregisteredagent.com, connecticutregisteredagent.com, corpkitnw.com, corporatetools.com, corporationregisteredagent.com, dashincorporators.com, delawareregisteredagent.com, delawareregisteredagentservice.com, domainregistry.com, filingsmadeeasy.com, fincenfiling.com, floridaregisteredagent.com, floridaregisteredagent.net, form-a-corp.com, formed.com, georgiaregisteredagent.com, harborcompliance.com, hawaiiregisteredagent.com, howtostartanllc.com, idahoregisteredagent.com, illinoisregisteredagent.net, incorporate.me, incorporatefast.com, indianaregisteredagent.com, iowaregisteredagent.com, kansasregisteredagent.com, kentuckyregisteredagent.com, lawoncall.com, lawyeragents.com, legalregisteredagentservices.com, llc-registeredagent.com, llcguardian.com, louisianaregisteredagent.com, maineregisteredagent.com, marylandregisteredagent.com, marylandresidentagent.com, massachusettsregisteredagent.com, michiganregisteredagent.com, minnesotaregisteredagent.com, mississippiregisteredagent.com, missouriregisteredagent.com, montanaregisteredagent.net, nationalregisteredagentservice.com, nebraskaregisteredagent.com, nevadaresidentagent.com, newhampshireregisteredagent.com, newjerseyregisteredagent.com, newmexicollcs.com, newmexicoregisteredagent.com, newyorkllcs.com, newyorkregisteredagent.com, northcarolinaregisteredagent.net, northdakotaregisteredagent.com, northdakotaregisteredagent.net, northwestregisteredagent.com, ohioregisteredagent.com, ohiostatutoryagent.com, oklahomaregisteredagent.com, oregonllcs.com, oregonregisteredagent.com, pacommercialregisteredofficeprovider.com, pennsylvaniaregisteredagent.com, processagent.com, radregisteredagents.com, registered-agent.net, registeredagentoffice.com, registeredagentservice.net, registeredagentsinc.com, residentagent.net, rhodeislandregisteredagent.com, rockymountainregisteredagent.com, rvmail.com, sasquatchmail.com, southcarolinaregisteredagent.com, southdakotaregisteredagent.com, speedy-incorporation.com, statutoryagent.com, tennesseeregisteredagent.com, texasregisteredagent.com, texasregisteredagent.net, texasregisteredagents.com, utahregisteredagent.com, varegisteredagent.com, vermontregisteredagent.com, virginia-registeredagent.net, virginiaregisteredagent.com, washingtondcregisteredagent.com, washingtonllcs.com, washingtonregisteredagent.com, washingtonregisteredagent.io, washingtonregisteredagent.net, westvirginiaregisteredagent.com, wisconsinregisteredagent.net, wyomingagents.com, wyomingmailforwarding.com, wyomingregisteredagent.com, wyregisteredagent.net

## Impact

This information allows competitors to:
- Identify all white-label customers and their business relationships with NWRA
- Target NWRA's business partners for competitive purposes
- Understand the full scope of NWRA's infrastructure sharing model
- Map infrastructure to identify attack targets sharing the same backend

Notable partners include: `harborcompliance.com` (major compliance services firm), `domainregistry.com`, `fincenfiling.com` (FinCEN reporting), `lawoncall.com` (legal services), and 100+ registered agent brands.

## Remediation

Move white-label brand configurations to a server-side API endpoint that returns only the configuration relevant to the current request's domain, rather than embedding all 120 configurations in a client-side bundle.

```javascript
// Instead of hardcoded object in bundle:
// fetchBrandConfig(domain) → GET /api/v1/brand-config?domain=example.com

async setupColorsAndLogo() {
  const config = await this.$store.dispatch('brand/fetchConfig', this.websiteUrl);
  this.websitePrimaryColor = config.primary;
  this.websiteSecondaryColor = config.secondary;
}
```
