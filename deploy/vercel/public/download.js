'use strict';

// Visibility is an availability check. Windows verifies the downloaded package.
async function showReleaseIfAvailable(download, status, request = fetch) {
  download.hidden = true;
  status.textContent = 'Installer web sedang disiapkan.';
  const installerUrl = new URL(download.href);
  const policy = await request(new URL('/web-release.json', installerUrl), { cache: 'no-store' });
  if (!policy.ok) return;
  const { enabled, publisher } = await policy.json();
  if (enabled !== true || typeof publisher !== 'string' || !publisher.trim() ||
      ['CN=Fredit PDF Uji', 'CN=Freedit PDF Web Validation'].includes(publisher)) return;
  status.textContent = 'Installer belum dapat diakses. Coba lagi nanti.';

  const response = await request(installerUrl, { cache: 'no-cache', redirect: 'error' });
  if (!response.ok || response.headers.get('content-type')?.split(';')[0] !== 'application/appinstaller') return;
  const xml = new DOMParser().parseFromString(await response.text(), 'application/xml');
  const installer = xml.documentElement;
  const namespace = 'http://schemas.microsoft.com/appx/appinstaller/2021';
  const packages = installer.getElementsByTagNameNS(namespace, 'MainPackage');
  const pkg = packages[0];
  const version = installer.getAttribute('Version');
  if (
    installer.namespaceURI !== namespace || installer.localName !== 'AppInstaller' ||
    installer.getAttribute('Uri') !== installerUrl.href ||
    !/^[1-9]\d{0,4}(?:\.(?:0|[1-9]\d{0,4})){3}$/.test(version ?? '') ||
    version.split('.').some(part => Number(part) > 65535) ||
    packages.length !== 1 || pkg.parentNode !== installer ||
    pkg.getAttribute('Name') !== 'FreditPDF.Desktop' || pkg.getAttribute('Publisher') !== publisher ||
    pkg.getAttribute('ProcessorArchitecture') !== 'x64' || pkg.getAttribute('Version') !== version
  ) return;

  const url = new URL(`/releases/${version}/FreditPDF-x64.msix`, installerUrl);
  if (pkg.getAttribute('Uri') !== url.href) return;
  const msix = await request(url, { method: 'HEAD', redirect: 'error' });
  if (!msix.ok || msix.headers.get('content-type')?.split(';')[0] !== 'application/msix') return;
  status.textContent = `Versi ${version} · ${publisher}`;
  download.hidden = false;
}

const download = document.getElementById('download');
const releaseStatus = document.getElementById('release-status');
showReleaseIfAvailable(download, releaseStatus).catch(() => {
  download.hidden = true;
  releaseStatus.textContent = 'Status installer belum dapat diperiksa. Coba lagi nanti.';
});
