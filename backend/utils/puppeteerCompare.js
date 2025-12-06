import puppeteer from "puppeteer";

export async function compareWebsites(url1, url2) {
    const browser = await puppeteer.launch();
    const page1 = await browser.newPage();
    await page1.goto(url1);
    const html1 = await page1.content();

    const page2 = await browser.newPage();
    await page2.goto(url2);
    const html2 = await page2.content();

    await browser.close();

    let similarity = (html1 === html2) ? 100 : (100 - Math.abs(len(html1) - len(html2)) / max(len(html1), len(html2)) * 100);

    return { type: "website", similarity };
}
