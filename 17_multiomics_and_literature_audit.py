from __future__ import annotations

import csv
import datetime as dt
import hashlib
import json
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "原始数据" / "14_multiomics"
LIT = ROOT / "材料方法" / "literature_audit"
HARMONIZED = ROOT / "原始数据" / "07_mr" / "primary_mr_harmonized_snps_v2_checked.tsv"
TARGETS = ROOT / "原始数据" / "03_instruments" / "drug_targets" / "eqtlgen_drug_target_lead_instruments_checked.tsv"


def read(path: Path) -> list[dict[str, str]]:
    if not path.exists() or not path.stat().st_size:
        return []
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle, delimiter="\t"))


def write(path: Path, rows: list[dict[str, object]], fields: list[str] | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = fields or (list(rows[0]) if rows else ["status"])
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, delimiter="\t", extrasaction="ignore"); writer.writeheader(); writer.writerows(rows)


def request(url: str, data: bytes | None = None, content_type: str = "application/json", timeout: int = 90):
    headers = {"User-Agent":"pain-sleep-audit/2026-08-23","Accept":"application/json"}
    if data is not None: headers["Content-Type"] = content_type
    req = urllib.request.Request(url, data=data, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as response:
        return response.status, response.read()


def vep(rsids: list[str], accessed: str) -> tuple[list[dict[str, object]], dict[str, object]]:
    url = "https://rest.ensembl.org/vep/human/id"
    payload = json.dumps({"ids":rsids}).encode()
    try:
        status, body = request(url, payload)
        (OUT / "vep_response.json").write_bytes(body)
        parsed = json.loads(body); rows=[]
        for item in parsed:
            symbols = sorted({x.get("gene_symbol") for x in item.get("transcript_consequences",[]) if x.get("gene_symbol")})
            rows.append({"rsid":item.get("id",""),"input":item.get("input",""),"assembly_name":item.get("assembly_name",""),"seq_region_name":item.get("seq_region_name",""),"start":item.get("start",""),"most_severe_consequence":item.get("most_severe_consequence",""),"gene_symbols":";".join(symbols),"accessed_at_utc":accessed,"http_status":status})
        return rows,{"resource":"Ensembl VEP","status":"Complete","http_status":status,"input_count":len(rsids),"success_count":len(rows),"failure_count":len(rsids)-len(rows),"url":url,"cache":"原始数据/14_multiomics/vep_response.json","notes":"Human endpoint; assembly returned per result"}
    except Exception as exc:
        return [],{"resource":"Ensembl VEP","status":"Partial","http_status":getattr(exc,"code",""),"input_count":len(rsids),"success_count":0,"failure_count":len(rsids),"url":url,"cache":"","notes":repr(exc)}


def opentargets(target_rows: list[dict[str,str]], accessed: str):
    url="https://api.platform.opentargets.org/api/v4/graphql"; output=[]; audit=[]
    query="query Target($ensemblId: String!) { target(ensemblId: $ensemblId) { id approvedSymbol knownDrugs(size: 5) { count rows { drug { id name } phase status disease { id name } } } } }"
    for row in target_rows:
        ensembl=row.get("ensembl_gene","").split(".")[0]
        body=json.dumps({"query":query,"variables":{"ensemblId":ensembl}}).encode()
        try:
            status,payload=request(url,body); parsed=json.loads(payload); target=(parsed.get("data") or {}).get("target") or {}
            cache=OUT/f"opentargets_{row['target_gene']}.json"; cache.write_bytes(payload)
            drugs=(target.get("knownDrugs") or {}).get("rows") or []
            if not drugs: output.append({"target_gene":row["target_gene"],"ensembl_gene":ensembl,"approved_symbol":target.get("approvedSymbol",""),"drug_id":"","drug_name":"","disease":"","phase":"","status":"no_known_drug_rows_returned","accessed_at_utc":accessed})
            for drug in drugs:
                output.append({"target_gene":row["target_gene"],"ensembl_gene":ensembl,"approved_symbol":target.get("approvedSymbol",""),"drug_id":drug.get("drug",{}).get("id",""),"drug_name":drug.get("drug",{}).get("name",""),"disease":drug.get("disease",{}).get("name",""),"phase":drug.get("phase",""),"status":drug.get("status",""),"accessed_at_utc":accessed})
            audit.append({"gene":row["target_gene"],"ensembl_gene":ensembl,"http_status":status,"response_bytes":len(payload),"status":"Complete","error":""})
        except Exception as exc: audit.append({"gene":row.get("target_gene",""),"ensembl_gene":ensembl,"http_status":getattr(exc,"code",""),"response_bytes":0,"status":"Partial","error":repr(exc)})
    return output,audit,{"resource":"Open Targets Platform GraphQL","status":"Complete" if audit and all(x["status"]=="Complete" for x in audit) else "Partial","http_status":"per-gene","input_count":len(target_rows),"success_count":sum(x["status"]=="Complete" for x in audit),"failure_count":sum(x["status"]!="Complete" for x in audit),"url":url,"cache":"原始数据/14_multiomics/opentargets_*.json","notes":"Known-drug rows are annotation only, not MR evidence"}


def enrichr(genes: list[str], accessed: str):
    add_url="https://maayanlab.cloud/Enrichr/addList"; enrich_url="https://maayanlab.cloud/Enrichr/enrich"
    try:
        form=urllib.parse.urlencode({"list":"\n".join(genes),"description":"pain_sleep_target_genes_20260823"}).encode()
        status,body=request(add_url,form,"application/x-www-form-urlencoded"); added=json.loads(body); user_list_id=added["userListId"]
        url=enrich_url+"?"+urllib.parse.urlencode({"userListId":user_list_id,"backgroundType":"KEGG_2021_Human"})
        status2,body2=request(url); (OUT/"enrichr_KEGG_2021_Human_response.json").write_bytes(body2); parsed=json.loads(body2)
        rows=[]
        for value in parsed.get("KEGG_2021_Human",[]):
            rows.append({"rank":value[0],"term":value[1],"pvalue":value[2],"zscore":value[3],"combined_score":value[4],"overlap_genes":";".join(value[5]),"adjusted_pvalue":value[6],"gene_set_library":"KEGG_2021_Human","input_genes":";".join(genes),"accessed_at_utc":accessed})
        return rows,{"resource":"Enrichr","status":"Complete","http_status":status2,"input_count":len(genes),"success_count":len(rows),"failure_count":0,"url":url,"cache":"原始数据/14_multiomics/enrichr_KEGG_2021_Human_response.json","notes":"Exploratory pathway over-representation; input is selected target/circadian genes"}
    except Exception as exc:
        return [],{"resource":"Enrichr","status":"Partial","http_status":getattr(exc,"code",""),"input_count":len(genes),"success_count":0,"failure_count":len(genes),"url":add_url,"cache":"","notes":repr(exc)}


def main() -> None:
    OUT.mkdir(parents=True,exist_ok=True); LIT.mkdir(parents=True,exist_ok=True); accessed=dt.datetime.now(dt.timezone.utc).isoformat()
    rsids=sorted({row["rsid"] for row in read(HARMONIZED)}); target_rows=read(TARGETS); genes=sorted({row["target_gene"] for row in target_rows})
    vep_rows,vep_audit=vep(rsids,accessed); ot_rows,ot_audit,ot_resource=opentargets(target_rows,accessed); enrich_rows,enrich_audit=enrichr(genes,accessed)
    write(OUT/"vep_annotation_results.tsv",vep_rows,["rsid","input","assembly_name","seq_region_name","start","most_severe_consequence","gene_symbols","accessed_at_utc","http_status"])
    write(OUT/"opentargets_results.tsv",ot_rows,["target_gene","ensembl_gene","approved_symbol","drug_id","drug_name","disease","phase","status","accessed_at_utc"])
    write(OUT/"opentargets_request_audit.tsv",ot_audit,["gene","ensembl_gene","http_status","response_bytes","status","error"])
    write(OUT/"enrichr_pathway_results.tsv",enrich_rows,["rank","term","pvalue","zscore","combined_score","overlap_genes","adjusted_pvalue","gene_set_library","input_genes","accessed_at_utc"])
    resources=[vep_audit,ot_resource,enrich_audit,
      {"resource":"eQTLGen mapping","status":"Complete","http_status":"local","input_count":len(target_rows),"success_count":len(target_rows),"failure_count":0,"url":"https://www.eqtlgen.org/","cache":str(TARGETS.relative_to(ROOT)),"notes":"Whole-blood significant cis-eQTL product"},
      {"resource":"GTEx tissue enrichment","status":"Not executed","http_status":"","input_count":len(genes),"success_count":0,"failure_count":len(genes),"url":"https://gtexportal.org/home/","cache":"","notes":"No project-contained versioned tissue expression matrix or auditable enrichment endpoint"},
      {"resource":"Azimuth single-cell enrichment","status":"Not executed","http_status":"","input_count":len(genes),"success_count":0,"failure_count":len(genes),"url":"https://azimuth.hubmapconsortium.org/","cache":"","notes":"No versioned Seurat reference/model in project and no stable bulk API"},
      {"resource":"FUMA/MAGMA","status":"Not executed","http_status":"","input_count":3,"success_count":0,"failure_count":3,"url":"https://fuma.ctglab.nl/","cache":"","notes":"No project-contained MAGMA executable, SNP-gene annotation, and matched genotype LD reference"},
    ]
    write(OUT/"multiomics_resource_audit.tsv",resources)
    literature=[
      {"topic":"MCP -> OSA prior MR","title":"Mendelian Randomization Analysis Identifies Causal Effects of Multi-Site Chronic Pain on Obstructive Sleep Apnea","year":2025,"pmid":"40124580","doi":"10.2147/NSS.S487056","url":"https://pubmed.ncbi.nlm.nih.gov/40124580/","relevance":"Direct overlap with primary MCP->OSA question; used an older FinnGen OSA release","novelty_impact":"Current MCP->FinnGen R11 OSA analysis is update/replication, not first discovery"},
      {"topic":"Insomnia -> pain","title":"Insomnia and short sleep duration, but not chronotype, is associated with chronic widespread pain","year":2024,"pmid":"38914770","doi":"10.1007/s00296-024-05636-y","url":"https://pubmed.ncbi.nlm.nih.gov/38914770/","relevance":"CAUSE analysis supports sleep-to-pain direction","novelty_impact":"Jansen->MCP cannot be described as first evidence"},
      {"topic":"Sleep characteristics -> multisite pain","title":"The causal relationship between sleep characteristics and multi-site pain perception","year":2024,"pmid":"39193526","doi":"","url":"https://pubmed.ncbi.nlm.nih.gov/39193526/","relevance":"MR across sleep traits and site-specific pain","novelty_impact":"Positions current MCP phenotype analysis within existing literature"},
      {"topic":"Pain and mental disorders","title":"Exploring the bidirectional relationship between pain and mental disorders","year":2023,"pmid":"37415130","doi":"","url":"https://pubmed.ncbi.nlm.nih.gov/37415130/","relevance":"Includes insomnia and multisite pain directions","novelty_impact":"Avoid first-proof language"},
      {"topic":"Gut microbiota and insomnia","title":"Appraising the Effects of Gut Microbiota on Insomnia Risk Through Genetic Causal Analysis","year":2025,"pmid":"39754389","doi":"","url":"https://pubmed.ncbi.nlm.nih.gov/39754389/","relevance":"MiBioGen, Neale and FinnGen insomnia MR","novelty_impact":"Microbiota screen is replication/hypothesis-generating"},
      {"topic":"Gut-immune-insomnia","title":"Gut Microbiota, Immune Phenotypes, and Insomnia: A Two-Sample Mendelian Randomization Study","year":2026,"pmid":"42371562","doi":"10.2147/NSS.S597195","url":"https://pubmed.ncbi.nlm.nih.gov/42371562/","relevance":"731 immune traits and insomnia mediation","novelty_impact":"No complete-chain result here must be reported without selective nominal reconstruction"},
      {"topic":"Independent OSA GWAS candidate","title":"Genome-wide analysis in over 1.6 million participants uncovers 147 loci associated with obstructive sleep apnoea","year":2025,"pmid":"41292649","doi":"","url":"https://pubmed.ncbi.nlm.nih.gov/41292649/","relevance":"Potential independent OSA replication resource","novelty_impact":"Not executed because a legally usable, field-complete summary file/accession was not acquired and verified in this run"},
      {"topic":"Immune phenotypes source","title":"Complex genetic signatures in immune cells underlie autoimmunity and inform therapy","year":2020,"pmid":"32929287","doi":"10.1038/s41588-020-0684-4","url":"https://pubmed.ncbi.nlm.nih.gov/32929287/","relevance":"Original 731 immune-cell-trait GWAS in Sardinians","novelty_impact":"Lead-association-only immune MR remains exploratory"},
    ]
    write(LIT/"literature_innovation_audit.tsv",literature)
    replication=[{"candidate":"2025 OSA meta-analysis, PMID 41292649","status":"Not executed","search_scope":"PubMed; GWAS Catalog web/search; OpenGWAS UKB sleep-apnoea phenotype","exclusion_reason":"No field-complete, versioned, legally redistributable summary-statistics file was acquired and integrity-checked in the current workspace; UKB candidate may overlap MCP UKB and requires access controls","impact":"External independent replication remains outstanding"}]
    write(LIT/"independent_osa_replication_search.tsv",replication)
    summary={"vep":vep_audit["status"],"open_targets":ot_resource["status"],"enrichr":enrich_audit["status"],"literature_records":len(literature),"independent_osa_replication":"Not executed"}
    (OUT/"multiomics_literature_summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(summary,ensure_ascii=False))


if __name__ == "__main__":
    main()
