// Exact additional hosts for the pinned official PDF catalog. Keep the reviewed
// register's existing domain policy separate from the publication catalog.
const pinnedHosts=new Set([
  'bprd.mha.gov.in','cag.gov.in','cic.gov.in','www.labour.gov.in','labour.gov.in',
  'api.sci.gov.in','py.gov.in','wbconsumers.gov.in','bombayhighcourt.gov.in',
  'cdnbbsr.s3waas.gov.in','aphc.gov.in','ldo.mohua.gov.in','sclsc.gov.in'
]);
const reviewedDomains=['indiacode.nic.in','legislative.gov.in','egazette.gov.in'];

export function officialUrl(raw) {
  try {
    const url=new URL(raw);
    if(url.protocol!=='https:'||url.username||url.password||url.port)return null;
    if(pinnedHosts.has(url.hostname)||reviewedDomains.some(domain=>
      url.hostname===domain||url.hostname.endsWith('.'+domain)))return url.href;
  }catch{return null;}
  return null;
}
