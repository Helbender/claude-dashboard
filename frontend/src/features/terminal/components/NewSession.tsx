import { Button } from "@chakra-ui/react";
import { Link } from "@tanstack/react-router";
import { LuPlus } from "react-icons/lu";

export function NewSession() {
  return (
    <Button asChild size="sm" colorPalette="brand" w="full">
      <Link to="/new" search={({ cwd }) => ({ cwd })}>
        <LuPlus /> Nova sessão
      </Link>
    </Button>
  );
}
