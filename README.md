# Odoo Finland: free Finnish modules for Odoo 19 and 20

Company lookup by Y-tunnus, a six-step Finnish setup and a monthly health report. Free, open source, tested on Odoo Community.

Suomeksi: [odoo-suomi.marginnotes.me](https://odoo-suomi.marginnotes.me/)

## Finnish company lookup (Y-tunnus / YTJ)

`l10n_fi_ytj_lookup`

Type a Finnish business ID on a new contact and the name, address, VAT number and website fill in by themselves. Or search by name.

- Data comes straight from the official Finnish register (PRH open data). No API key and no fee.
- Shows whether the company is VAT registered and in the prepayment register, and warns if it is bankrupt, in liquidation or closed.
- Finds the existing customer instead of creating a duplicate.
- Never overwrites a contact that already has a name unless you choose the company yourself.
- Rejects mistyped business IDs with the official check digit.

![Search the register by name or business ID](l10n_fi_ytj_lookup/static/description/lookup.png)

Open Contacts and choose Finnish company lookup, or type FI and the business ID in the VAT field of a new contact.
On an existing contact, press Company register at the top.

## Finnish quick start

`l10n_fi_quickstart`

One page that takes a new Odoo Community or Enterprise database to a Finnish setup in six steps, and shows what is still missing.

- Company details from the official register.
- Finnish language, chart of accounts, taxes and VAT report lines.
- Finnish reference numbers (viitenumero) on customer invoices.
- Bank account and Peppol e-invoicing registration.
- Refuses to replace the accounts of a company that already has journal entries.

![Six steps, three already done](l10n_fi_quickstart/static/description/quick2.png)

Open Invoicing > Configuration > Finnish quick start.
E-invoicing uses Odoo's own Peppol service. Customers who only take Finvoice through a bank need a separate operator.

## Monthly health report

`monthly_health_report`

Checks your Odoo on the first of every month and emails the result in plain language, so problems surface before customers call.

- Scheduled jobs that fail, run late or have been switched off by Odoo.
- Emails that failed or are stuck in the queue.
- Errors in the log, unfinished installations, free disk space and database growth.
- Users who have not signed in for 90 days.
- Says so plainly when something could not be checked. Nothing leaves your server except the email you ask for.

![The report](monthly_health_report/static/description/health.png)

Add the recipients in Settings > General Settings > Health report.
To check right away, open Settings > Health report > Check now.

## Install

Downloads: [releases](https://github.com/wiks-sq/odoo-finland/releases). Pick the zip for your Odoo version, or clone the branch `19.0` or `20.0`.

1. Download the zip for your Odoo version and unpack the folders into your addons folder.
2. Restart Odoo, turn on developer mode and choose Apps > Update Apps List.
3. Search for the module and press Activate.

Odoo Online does not allow third-party modules, so you need your own server, a hosting provider or Odoo.sh.

## Questions

**Does it work with the free Community edition?** Yes. All three modules are tested on Odoo Community 19 and 20.

**Does it work on Odoo Online?** No. Odoo Online does not allow modules like these. You need your own server, a hosting provider or Odoo.sh.

**What does it cost?** Nothing. The modules are open source under the LGPL-3 licence.

**Where does the company data come from?** From the open data service of the Finnish Patent and Registration Office (PRH), the same register behind ytj.fi. Odoo sends it only the business ID or name you search for.

**Can I send Finvoice e-invoices?** The quick start registers you in Peppol, which reaches customers on that network. For Finvoice through banks you need an operator such as Apix or Maventa and its module.

## Development

The source is the `19.0` branch. `build.py 20.0 TARGET` writes the Odoo 20 version, which only differs in the version number and the access-rights file.
Run the tests with `odoo-bin -d test -i MODULE --test-tags /MODULE --stop-after-init`.

Independent project. Not affiliated with Odoo S.A. or the Finnish Patent and Registration Office.

Licence: LGPL-3.
