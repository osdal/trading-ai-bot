import { z } from "zod/v4";
/**
 * Цепочка компенсации убытка.
 * status:
 *   free   — долг свободен, ждёт что его захватит следующий сигнал
 *   locked — долг захвачен конкретным ботом/сделкой, позиция открыта
 *   closed — цепочка закрыта (компенсатор закрылся в плюс)
 */
export declare const recoveryChainsTable: import("drizzle-orm/sqlite-core").SQLiteTableWithColumns<{
    name: "recovery_chains";
    schema: undefined;
    columns: {
        id: import("drizzle-orm/sqlite-core").SQLiteColumn<{
            name: "id";
            tableName: "recovery_chains";
            dataType: "number";
            columnType: "SQLiteInteger";
            data: number;
            driverParam: number;
            notNull: true;
            hasDefault: true;
            isPrimaryKey: true;
            isAutoincrement: false;
            hasRuntimeDefault: false;
            enumValues: undefined;
            baseColumn: never;
            identity: undefined;
            generated: undefined;
        }, {}, {}>;
        debt_amount: import("drizzle-orm/sqlite-core").SQLiteColumn<{
            name: "debt_amount";
            tableName: "recovery_chains";
            dataType: "number";
            columnType: "SQLiteReal";
            data: number;
            driverParam: number;
            notNull: true;
            hasDefault: false;
            isPrimaryKey: false;
            isAutoincrement: false;
            hasRuntimeDefault: false;
            enumValues: undefined;
            baseColumn: never;
            identity: undefined;
            generated: undefined;
        }, {}, {}>;
        status: import("drizzle-orm/sqlite-core").SQLiteColumn<{
            name: "status";
            tableName: "recovery_chains";
            dataType: "string";
            columnType: "SQLiteText";
            data: string;
            driverParam: string;
            notNull: true;
            hasDefault: true;
            isPrimaryKey: false;
            isAutoincrement: false;
            hasRuntimeDefault: false;
            enumValues: [string, ...string[]];
            baseColumn: never;
            identity: undefined;
            generated: undefined;
        }, {}, {
            length: number | undefined;
        }>;
        locked_by: import("drizzle-orm/sqlite-core").SQLiteColumn<{
            name: "locked_by";
            tableName: "recovery_chains";
            dataType: "string";
            columnType: "SQLiteText";
            data: string;
            driverParam: string;
            notNull: false;
            hasDefault: false;
            isPrimaryKey: false;
            isAutoincrement: false;
            hasRuntimeDefault: false;
            enumValues: [string, ...string[]];
            baseColumn: never;
            identity: undefined;
            generated: undefined;
        }, {}, {
            length: number | undefined;
        }>;
        locked_trade_id: import("drizzle-orm/sqlite-core").SQLiteColumn<{
            name: "locked_trade_id";
            tableName: "recovery_chains";
            dataType: "number";
            columnType: "SQLiteInteger";
            data: number;
            driverParam: number;
            notNull: false;
            hasDefault: false;
            isPrimaryKey: false;
            isAutoincrement: false;
            hasRuntimeDefault: false;
            enumValues: undefined;
            baseColumn: never;
            identity: undefined;
            generated: undefined;
        }, {}, {}>;
        created_at: import("drizzle-orm/sqlite-core").SQLiteColumn<{
            name: "created_at";
            tableName: "recovery_chains";
            dataType: "string";
            columnType: "SQLiteText";
            data: string;
            driverParam: string;
            notNull: true;
            hasDefault: false;
            isPrimaryKey: false;
            isAutoincrement: false;
            hasRuntimeDefault: false;
            enumValues: [string, ...string[]];
            baseColumn: never;
            identity: undefined;
            generated: undefined;
        }, {}, {
            length: number | undefined;
        }>;
        updated_at: import("drizzle-orm/sqlite-core").SQLiteColumn<{
            name: "updated_at";
            tableName: "recovery_chains";
            dataType: "string";
            columnType: "SQLiteText";
            data: string;
            driverParam: string;
            notNull: true;
            hasDefault: false;
            isPrimaryKey: false;
            isAutoincrement: false;
            hasRuntimeDefault: false;
            enumValues: [string, ...string[]];
            baseColumn: never;
            identity: undefined;
            generated: undefined;
        }, {}, {
            length: number | undefined;
        }>;
        closed_at: import("drizzle-orm/sqlite-core").SQLiteColumn<{
            name: "closed_at";
            tableName: "recovery_chains";
            dataType: "string";
            columnType: "SQLiteText";
            data: string;
            driverParam: string;
            notNull: false;
            hasDefault: false;
            isPrimaryKey: false;
            isAutoincrement: false;
            hasRuntimeDefault: false;
            enumValues: [string, ...string[]];
            baseColumn: never;
            identity: undefined;
            generated: undefined;
        }, {}, {
            length: number | undefined;
        }>;
    };
    dialect: "sqlite";
}>;
export declare const insertRecoveryChainSchema: z.ZodObject<{
    updated_at: z.ZodString;
    status: z.ZodOptional<z.ZodString>;
    created_at: z.ZodString;
    debt_amount: z.ZodNumber;
    locked_by: z.ZodOptional<z.ZodNullable<z.ZodString>>;
    locked_trade_id: z.ZodOptional<z.ZodNullable<z.ZodInt>>;
    closed_at: z.ZodOptional<z.ZodNullable<z.ZodString>>;
}, {
    out: {};
    in: {};
}>;
export type InsertRecoveryChain = z.infer<typeof insertRecoveryChainSchema>;
export type RecoveryChain = typeof recoveryChainsTable.$inferSelect;
//# sourceMappingURL=recovery.d.ts.map