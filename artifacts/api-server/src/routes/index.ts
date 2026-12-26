import { Router } from "express";
import botsRouter        from "./bots";
import tradesRouter      from "./trades";
import binanceSyncRouter from "./binance-sync";
import refreshRouter     from "./refresh";
import tradingRouter     from "./trading";
import pairsRouter       from "./pairs";
import historyRouter     from "./history";
import tickerRouter      from "./ticker";
import indicatorsRouter  from "./indicators";
import liveRouter        from "./live";
import manualOrdersRouter from "./manual-orders";
import marketRouter      from "./market";

const router = Router();

router.get("/healthz", (_req, res) => res.json({ status: "ok" }));
router.use("/bots",         botsRouter);
router.use("/trades",       tradesRouter);
router.use("/binance-sync", binanceSyncRouter);
router.use("/refresh",      refreshRouter);
router.use("/trading",      tradingRouter);
router.use("/pairs",        pairsRouter);
router.use("/history",      historyRouter);
router.use("/ticker",       tickerRouter);
router.use("/indicators",   indicatorsRouter);
router.use("/live",         liveRouter);
router.use("/manual-orders", manualOrdersRouter);
router.use("/market",       marketRouter);

export default router;
