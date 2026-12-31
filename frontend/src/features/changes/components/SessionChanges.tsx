import { Box, HStack, SkeletonText, Stack, Text } from "@chakra-ui/react";
import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { changesQuery, type FileChange } from "@/features/changes/services";

/** What differs from the last commit in the session's folder. */
export function SessionChanges({ sessionId }: { sessionId: string }) {
  const { data, error } = useQuery(changesQuery(sessionId));
  if (!data) {
    return error ? (
      <Text color="fg.error" textStyle="sm" role="alert">
        {error.message}
      </Text>
    ) : (
      <SkeletonText noOfLines={4} />
    );
  }
  const { is_repository, files, untracked } = data;
  if (files.length + untracked.length === 0) {
    return (
      <Text color="fg.muted" textStyle="sm">
        {is_repository
          ? "Sem alterações desde o último commit."
          : "A pasta desta sessão não é um repositório git."}
      </Text>
    );
  }
  return (
    <Stack gap="4">
      <Text color="fg.muted" textStyle="sm">
        Tudo o que mudou na pasta desde o último commit, mesmo fora desta
        sessão.
      </Text>
      {files.length > 0 && (
        <Box borderWidth="1px" rounded="lg" overflow="hidden" divideY="1px">
          {files.map((file) => (
            <FileRow key={file.path} file={file} />
          ))}
        </Box>
      )}
      {untracked.length > 0 && (
        <section>
          <Text fontWeight="medium" textStyle="sm" mb="1">
            Ficheiros novos, ainda fora do git
          </Text>
          <Box
            as="ul"
            listStyleType="none"
            fontFamily="mono"
            textStyle="sm"
            color="fg.muted"
          >
            {untracked.map((path) => (
              <Text as="li" key={path} overflowWrap="anywhere">
                {path}
              </Text>
            ))}
          </Box>
        </section>
      )}
    </Stack>
  );
}

function FileRow({ file }: { file: FileChange }) {
  // Patches are only drawn when open: there can be thousands of lines
  const [isOpen, setIsOpen] = useState(false);
  return (
    <details onToggle={({ currentTarget }) => setIsOpen(currentTarget.open)}>
      <HStack
        as="summary"
        px="3"
        py="2"
        gap="3"
        cursor="pointer"
        textStyle="sm"
        bg="bg.panel"
        _hover={{ bg: "bg.muted" }}
      >
        <Text fontFamily="mono" truncate title={file.path}>
          {file.path}
        </Text>
        <HStack
          ms="auto"
          flexShrink="0"
          gap="2"
          fontVariantNumeric="tabular-nums"
        >
          {file.added === null ? (
            <Text color="fg.muted">Binário</Text>
          ) : (
            <>
              <Text color="fg.success">+{file.added}</Text>
              <Text color="fg.error">−{file.removed}</Text>
            </>
          )}
        </HStack>
      </HStack>
      {isOpen && <Patch file={file} />}
    </details>
  );
}

const LINE_COLORS: Record<string, string> = {
  "+": "fg.success",
  "-": "fg.error",
  "@": "fg.subtle",
};

function Patch({ file }: { file: FileChange }) {
  // What comes before the first @@ repeats the file's name
  const start = file.patch.indexOf("\n@@");
  const lines = start < 0 ? [] : file.patch.slice(start + 1).split("\n");
  return (
    <Box
      as="pre"
      px="3"
      py="2"
      overflowX="auto"
      bg="bg.subtle"
      fontFamily="mono"
      textStyle="xs"
      tabIndex={0}
      aria-label={`Alterações em ${file.path}`}
    >
      {lines.map((line, index) => (
        <Box key={index} color={LINE_COLORS[line[0]] ?? "fg.muted"}>
          {line || " "}
        </Box>
      ))}
      {lines.length === 0 && "Sem texto para mostrar."}
      {file.is_patch_cut && "… cortado: vê o resto com git diff"}
    </Box>
  );
}
