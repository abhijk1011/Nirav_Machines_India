#!/usr/bin/env bash
# Download everything needed to rebuild the inventory into $1 (default: ./site).
set -euo pipefail
B=https://temp.niravmachinesindia.com
OUT=${1:-site}
mkdir -p "$OUT"/{prod_html,cat_html,page_html,svc_html,proj_html}
cd "$OUT"
for p in 1 2; do
  curl -sS "$B/wp-json/wc/store/v1/products?per_page=100&page=$p" -o store_products_$p.json
  curl -sS "$B/wp-json/wp/v2/product?per_page=100&page=$p" -o wp_products_$p.json
done
curl -sS "$B/wp-json/wp/v2/product_cat?per_page=100" -o wp_cats.json
curl -sS "$B/wp-json/wp/v2/pages?per_page=100" -o pages.json
curl -sS "$B/wp-json/wp/v2/posts?per_page=100" -o posts.json
curl -sS "$B/" -o home.html
for kind in product:prod_html page:page_html services:svc_html projects:proj_html; do
  curl -sS "$B/wp-sitemap-posts-${kind%%:*}-1.xml" | grep -o '<loc>[^<]*</loc>' | sed 's/<\/\?loc>//g' > "urls_${kind%%:*}.txt"
done
curl -sS "$B/wp-sitemap-taxonomies-product_cat-1.xml" | grep -o '<loc>[^<]*</loc>' | sed 's/<\/\?loc>//g' > urls_cat.txt
fetch() { while read -r u; do n=$(echo "$u" | sed "s#$B/##; s#/\$##; s#/#__#g"); [ -z "$n" ] && n=home; curl -sS --retry 3 -o "$2/$n.html" "$u"; done < "$1"; }
fetch urls_product.txt prod_html; fetch urls_cat.txt cat_html; fetch urls_page.txt page_html
fetch urls_services.txt svc_html; fetch urls_projects.txt proj_html
